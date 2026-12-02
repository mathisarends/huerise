package cli

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"

	"github.com/mathisarends/huerise/internal/profile"
)

const (
	exitError         = 1
	exitUsage         = 2
	exitNotFound      = 3
	exitNotConfigured = 4
)

type usageError struct{ err error }

func (e usageError) Error() string { return e.err.Error() }
func (e usageError) Unwrap() error { return e.err }

type errorReport struct {
	Error      string   `json:"error"`
	Code       string   `json:"code"`
	Candidates []string `json:"candidates,omitempty"`
}

func report(w io.Writer, err error, asJSON bool) int {
	var huegoErr *HuegoError
	if errors.As(err, &huegoErr) {
		return reportHuego(w, huegoErr, asJSON)
	}
	r, code := classify(err)
	if asJSON {
		_ = writeJSON(w, r)
	} else {
		_, _ = fmt.Fprintln(w, "Error:", r.Error)
	}
	return code
}

// huego was called with --json, so its stderr already is the error object
// agents expect; pass it and its exit code through unchanged.
func reportHuego(w io.Writer, err *HuegoError, asJSON bool) int {
	if asJSON {
		_, _ = w.Write(err.Stderr)
		return err.ExitCode
	}
	var r errorReport
	if json.Unmarshal(bytes.TrimSpace(err.Stderr), &r) != nil || r.Error == "" {
		r.Error = string(bytes.TrimSpace(err.Stderr))
	}
	_, _ = fmt.Fprintln(w, "Error from huego:", r.Error)
	return err.ExitCode
}

func classify(err error) (errorReport, int) {
	r := errorReport{Error: err.Error()}
	var (
		usage         usageError
		notFound      *profile.NotFoundError
		invalid       *profile.InvalidError
		notConfigured *profile.NotConfiguredError
	)
	switch {
	case errors.As(err, &usage):
		r.Code = "usage"
		return r, exitUsage
	case errors.As(err, &notFound):
		r.Code = "not_found"
		r.Candidates = notFound.Available
		return r, exitNotFound
	case errors.As(err, &invalid):
		r.Code = "config_invalid"
		return r, exitUsage
	case errors.As(err, &notConfigured):
		r.Code = "not_configured"
		return r, exitNotConfigured
	case errors.Is(err, errHuegoMissing):
		r.Code = "huego_missing"
		return r, exitNotConfigured
	}
	r.Code = "error"
	return r, exitError
}
