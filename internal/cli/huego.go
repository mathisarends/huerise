package cli

import (
	"bytes"
	"context"
	"errors"
	"io/fs"
	"os"
	"os/exec"
)

type Huego interface {
	Run(ctx context.Context, args ...string) error
}

type HuegoError struct {
	ExitCode int
	Stderr   []byte
}

func (e *HuegoError) Error() string { return "huego failed: " + string(bytes.TrimSpace(e.Stderr)) }

var errHuegoMissing = errors.New("huego not found on PATH; install huego v0.3 or set HUERISE_HUEGO")

type execHuego struct{ path string }

func findHuego() (Huego, error) {
	path := os.Getenv("HUERISE_HUEGO")
	if path == "" {
		var err error
		if path, err = exec.LookPath("huego"); err != nil {
			return nil, errHuegoMissing
		}
	}
	return execHuego{path: path}, nil
}

func (h execHuego) Run(ctx context.Context, args ...string) error {
	cmd := exec.CommandContext(ctx, h.path, args...)
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	err := cmd.Run()
	if errors.Is(err, fs.ErrNotExist) {
		return errHuegoMissing
	}
	var exitErr *exec.ExitError
	if errors.As(err, &exitErr) {
		return &HuegoError{ExitCode: exitErr.ExitCode(), Stderr: stderr.Bytes()}
	}
	return err
}
