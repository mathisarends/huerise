package cli

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"
)

type fakeHuego struct {
	calls [][]string
	fail  map[int]error
}

func (f *fakeHuego) Run(_ context.Context, args ...string) error {
	f.calls = append(f.calls, args)
	return f.fail[len(f.calls)]
}

var now = time.Date(2026, 12, 2, 7, 0, 0, 0, time.UTC)

type run struct {
	stdout, stderr string
	exit           int
	slept          []time.Duration
}

func execute(t *testing.T, huego *fakeHuego, config string, args ...string) run {
	t.Helper()
	path := filepath.Join(t.TempDir(), "profiles.yml")
	if err := os.WriteFile(path, []byte(config), 0o600); err != nil {
		t.Fatal(err)
	}
	var r run
	d := deps{
		huego: func() (Huego, error) { return huego, nil },
		now:   func() time.Time { return now },
		sleep: func(_ context.Context, d time.Duration) error { r.slept = append(r.slept, d); return nil },
	}
	root := newRoot("test", d)
	var stdout, stderr bytes.Buffer
	root.SetOut(&stdout)
	root.SetErr(&stderr)
	args = append([]string{"--config", path}, args...)
	root.SetArgs(args)
	if cmd, err := root.ExecuteC(); err != nil {
		r.exit = report(&stderr, err, wantsJSON(cmd, args))
	}
	r.stdout, r.stderr = stdout.String(), stderr.String()
	return r
}

const config = `
profiles:
  default: {scene: Bedroom/Energize, duration: 30m}
  weekend: {scene: Bedroom/Relax, duration: 45m}
`

func TestStartDimsThenFadesTheScene(t *testing.T) {
	huego := &fakeHuego{}
	r := execute(t, huego, config, "start", "--json")

	want := [][]string{
		{"scene", "activate", "--json", "--brightness", "1", "--transition", "0", "--", "Bedroom/Energize"},
		{"scene", "activate", "--json", "--transition", "1800", "--", "Bedroom/Energize"},
	}
	if r.exit != 0 || !slices.EqualFunc(huego.calls, want, slices.Equal) {
		t.Fatalf("exit %d, calls %q; want %q (stderr %s)", r.exit, huego.calls, want, r.stderr)
	}
	if !slices.Equal(r.slept, []time.Duration{settleDelay}) {
		t.Fatalf("slept %v", r.slept)
	}
	var out map[string]any
	if err := json.Unmarshal([]byte(r.stdout), &out); err != nil {
		t.Fatal(err)
	}
	if out["profile"] != "default" || out["duration_seconds"] != 1800.0 || out["ends_at"] != "2026-12-02T07:30:00Z" {
		t.Fatalf("output %v", out)
	}
}

func TestStartWithProfileAndDurationOverride(t *testing.T) {
	huego := &fakeHuego{}
	r := execute(t, huego, config, "start", "weekend", "--duration", "90s")

	if r.exit != 0 || len(huego.calls) != 2 {
		t.Fatalf("exit %d, calls %q", r.exit, huego.calls)
	}
	if got := huego.calls[1]; !slices.Equal(got[3:], []string{"--transition", "90", "--", "Bedroom/Relax"}) {
		t.Fatalf("fade call %q", got)
	}
	if !strings.Contains(r.stdout, "until 07:01") {
		t.Fatalf("stdout %q", r.stdout)
	}
}

func TestStartStopsWhenDimmingFails(t *testing.T) {
	stderr := `{"error":"no scene named \"Energize\"","code":"not_found"}` + "\n"
	huego := &fakeHuego{fail: map[int]error{1: &HuegoError{ExitCode: 3, Stderr: []byte(stderr)}}}
	r := execute(t, huego, config, "start", "--json")

	if r.exit != 3 || r.stderr != stderr || len(huego.calls) != 1 {
		t.Fatalf("exit %d, stderr %q, calls %d", r.exit, r.stderr, len(huego.calls))
	}
}

func TestStartReportsHuegoErrorsForHumans(t *testing.T) {
	huego := &fakeHuego{fail: map[int]error{2: &HuegoError{ExitCode: 5, Stderr: []byte(`{"error":"bridge unreachable","code":"unreachable"}`)}}}
	r := execute(t, huego, config, "start")

	if r.exit != 5 || r.stderr != "Error from huego: bridge unreachable\n" {
		t.Fatalf("exit %d, stderr %q", r.exit, r.stderr)
	}
}

func TestStartFailuresBeforeHuego(t *testing.T) {
	cases := []struct {
		name   string
		config string
		args   []string
		code   string
		exit   int
	}{
		{"unknown profile", config, []string{"start", "loud"}, "not_found", exitNotFound},
		{"invalid config", "profiles: {a: {scene: S}}", []string{"start"}, "config_invalid", exitUsage},
		{"non-positive duration", config, []string{"start", "--duration", "0s"}, "usage", exitUsage},
		{"duration above the bridge limit", config, []string{"start", "--duration", "2h"}, "usage", exitUsage},
		{"bad flag", config, []string{"start", "--fast"}, "usage", exitUsage},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			huego := &fakeHuego{}
			r := execute(t, huego, c.config, append(c.args, "--json")...)
			var report errorReport
			_ = json.Unmarshal([]byte(r.stderr), &report)
			if r.exit != c.exit || report.Code != c.code || len(huego.calls) != 0 {
				t.Fatalf("exit %d, stderr %q, calls %d", r.exit, r.stderr, len(huego.calls))
			}
		})
	}
}

func TestProfilesListsDefaultFirstClass(t *testing.T) {
	r := execute(t, &fakeHuego{}, config, "profiles", "--json")

	var out []profileJSON
	if err := json.Unmarshal([]byte(r.stdout), &out); err != nil {
		t.Fatal(err)
	}
	want := []profileJSON{
		{Name: "default", Scene: "Bedroom/Energize", DurationSeconds: 1800, Default: true},
		{Name: "weekend", Scene: "Bedroom/Relax", DurationSeconds: 2700},
	}
	if !slices.Equal(out, want) {
		t.Fatalf("got %+v", out)
	}
}
