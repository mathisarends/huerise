package commands

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestScenesList(t *testing.T) {
	t.Parallel()
	server := httptest.NewServer(http.HandlerFunc(func(writer http.ResponseWriter, request *http.Request) {
		if request.URL.Path != "/hue/rooms" {
			t.Errorf("path = %q", request.URL.Path)
		}
		writer.Header().Set("Content-Type", "application/json")
		_, _ = writer.Write([]byte(`[{
			"id":"7a6d3f2e-1111-4a11-9a11-1a2b3c4d5e6f","name":"Bedroom","scenes":[
				{"id":"7a6d3f2e-2222-4a11-9a11-1a2b3c4d5e6f","name":"Sunrise","brightness":null}
			]
		}]`))
	}))
	defer server.Close()

	stdout, stderr, exitCode := runTestCLI(t, server.URL, "scenes")
	if exitCode != 0 || !strings.Contains(stdout, "Sunrise") || !strings.Contains(stdout, "Bedroom") {
		t.Fatalf("exit = %d, stdout = %s, stderr = %s", exitCode, stdout, stderr)
	}
}

func TestStartSendsDurationOverride(t *testing.T) {
	t.Parallel()
	server := httptest.NewServer(http.HandlerFunc(func(writer http.ResponseWriter, request *http.Request) {
		if request.Method != http.MethodPost || request.URL.Path != "/daylight-alarm/start" {
			t.Errorf("request = %s %s", request.Method, request.URL.Path)
			return
		}
		var body map[string]any
		if err := json.NewDecoder(request.Body).Decode(&body); err != nil {
			t.Errorf("decode body: %v", err)
			return
		}
		if body["profile"] != "gentle" || body["request_id"] != "00000000-0000-4000-8000-000000000001" || body["duration_seconds"] != float64(60) {
			t.Errorf("body = %#v", body)
		}
		writer.Header().Set("Content-Type", "application/json")
		writer.WriteHeader(http.StatusAccepted)
		_, _ = writer.Write([]byte(`{"run_id":"00000000-0000-4000-8000-000000000001","status":"started","duration_seconds":60}`))
	}))
	defer server.Close()

	stdout, stderr, exitCode := runTestCLI(t, server.URL, "start", "--profile=gentle", "--request-id=00000000-0000-4000-8000-000000000001", "--duration-seconds=60", "--json", "--compact")
	if exitCode != 0 || !strings.Contains(stdout, `"duration_seconds":60`) {
		t.Fatalf("exit = %d, stdout = %s, stderr = %s", exitCode, stdout, stderr)
	}
}

func TestStop(t *testing.T) {
	t.Parallel()
	server := httptest.NewServer(http.HandlerFunc(func(writer http.ResponseWriter, request *http.Request) {
		if request.Method != http.MethodPost || request.URL.Path != "/daylight-alarm/stop" {
			t.Errorf("request = %s %s", request.Method, request.URL.Path)
		}
		writer.WriteHeader(http.StatusNoContent)
	}))
	defer server.Close()

	stdout, stderr, exitCode := runTestCLI(t, server.URL, "stop")
	if exitCode != 0 || !strings.Contains(stdout, "Stopped.") {
		t.Fatalf("exit = %d, stdout = %s, stderr = %s", exitCode, stdout, stderr)
	}
}

func runTestCLI(t *testing.T, baseURL string, args ...string) (string, string, int) {
	t.Helper()
	allArgs := append([]string{"--api-url=" + baseURL, "--api-key=test-key"}, args...)
	var stdout, stderr bytes.Buffer
	exitCode := Run(context.Background(), allArgs, strings.NewReader(""), &stdout, &stderr)
	return stdout.String(), stderr.String(), exitCode
}

func TestProfileFileCommands(t *testing.T) {
	contents := "version: 1\nprofiles: {}\n"
	path := filepath.Join(t.TempDir(), "profiles.yml")
	if err := os.WriteFile(path, []byte(contents), 0600); err != nil {
		t.Fatal(err)
	}
	for _, tt := range []struct{ command, method, path string }{
		{"validate", http.MethodPost, "/daylight-alarm/configuration/validate"},
		{"apply", http.MethodPut, "/daylight-alarm/profiles"},
	} {
		t.Run(tt.command, func(t *testing.T) {
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
				if req.Method != tt.method || req.URL.Path != tt.path {
					t.Errorf("unexpected %s %s", req.Method, req.URL.Path)
				}
				var body struct {
					Contents string `json:"contents"`
				}
				if err := json.NewDecoder(req.Body).Decode(&body); err != nil || body.Contents != contents {
					t.Errorf("unexpected profile payload: %v, %q", err, body.Contents)
				}
				w.Header().Set("Content-Type", "application/json")
				_, _ = w.Write([]byte(`{"revision":"abc"}`))
			}))
			defer server.Close()
			stdout, stderr, code := runTestCLI(t, server.URL, "configuration", tt.command, "-f", path, "--json", "--compact")
			if code != 0 || strings.TrimSpace(stdout) != `{"revision":"abc"}` {
				t.Fatalf("%d: %s %s", code, stdout, stderr)
			}
		})
	}
}
