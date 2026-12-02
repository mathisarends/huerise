package profile

import (
	"errors"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func write(t *testing.T, content string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "profiles.yml")
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestLoadSortsProfilesAndParsesDurations(t *testing.T) {
	path := write(t, `
profiles:
  weekend: {scene: Bedroom/Relax, duration: 45m}
  default: {scene: 6f1c0e9a-0000-0000-0000-000000000000, duration: 1800s}
`)
	profiles, err := Load(path)
	if err != nil {
		t.Fatal(err)
	}
	want := Profiles{
		{Name: "default", Scene: "6f1c0e9a-0000-0000-0000-000000000000", Duration: 30 * time.Minute},
		{Name: "weekend", Scene: "Bedroom/Relax", Duration: 45 * time.Minute},
	}
	if len(profiles) != len(want) || profiles[0] != want[0] || profiles[1] != want[1] {
		t.Fatalf("got %+v, want %+v", profiles, want)
	}
}

func TestLoadRejectsInvalidDocuments(t *testing.T) {
	cases := map[string]string{
		"empty":         ``,
		"no profiles":   `profiles: {}`,
		"unknown field": `profiles: {a: {scene: S, duration: 1m, colour: red}}`,
		"missing scene": `profiles: {a: {duration: 1m}}`,
		"bad duration":  `profiles: {a: {scene: S, duration: soon}}`,
		"zero duration": `profiles: {a: {scene: S, duration: 0s}}`,
		"too long":      `profiles: {a: {scene: S, duration: 101m}}`,
		"invalid name":  `profiles: {"my alarm": {scene: S, duration: 1m}}`,
	}
	for name, content := range cases {
		t.Run(name, func(t *testing.T) {
			_, err := Load(write(t, content))
			var invalid *InvalidError
			if !errors.As(err, &invalid) {
				t.Fatalf("got %v, want InvalidError", err)
			}
		})
	}
}

func TestLoadReportsMissingFile(t *testing.T) {
	_, err := Load(filepath.Join(t.TempDir(), "absent.yml"))
	var notConfigured *NotConfiguredError
	if !errors.As(err, &notConfigured) {
		t.Fatalf("got %v, want NotConfiguredError", err)
	}
}

func TestSelect(t *testing.T) {
	single := Profiles{{Name: "gentle"}}
	several := Profiles{{Name: "default"}, {Name: "gentle"}}
	withoutDefault := Profiles{{Name: "fast"}, {Name: "gentle"}}

	cases := []struct {
		name     string
		profiles Profiles
		arg      string
		want     string
	}{
		{"single profile is the default", single, "", "gentle"},
		{"default among several", several, "", "default"},
		{"named profile", several, "gentle", "gentle"},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			got, err := c.profiles.Select(c.arg)
			if err != nil || got.Name != c.want {
				t.Fatalf("got %q, %v; want %q", got.Name, err, c.want)
			}
		})
	}

	for _, c := range []struct {
		name     string
		profiles Profiles
		arg      string
	}{
		{"unknown name", several, "loud"},
		{"no default among several", withoutDefault, ""},
	} {
		t.Run(c.name, func(t *testing.T) {
			_, err := c.profiles.Select(c.arg)
			var notFound *NotFoundError
			if !errors.As(err, &notFound) || len(notFound.Available) != 2 {
				t.Fatalf("got %v, want NotFoundError listing both profiles", err)
			}
		})
	}
}
