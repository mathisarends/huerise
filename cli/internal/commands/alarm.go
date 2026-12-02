package commands

import (
	"fmt"
	"time"

	"github.com/google/uuid"
	"github.com/mathisarends/huerise/cli/internal/client"
)

type startCommand struct {
	Profile         string     `help:"Name of the configured profile."`
	RequestID       *uuid.UUID `name:"request-id" help:"Retry a start with the same UUID."`
	DurationSeconds int        `name:"duration-seconds" help:"Override the configured sunrise duration."`
	Watch           bool       `help:"Follow the fade in the terminal; leaving does not stop the alarm."`
}

type stopCommand struct{}

func (command startCommand) Run(runtime *Runtime) error {
	if command.DurationSeconds < 0 {
		return &commandError{Code: "usage", Message: "duration must be positive", ExitCode: 2}
	}
	if command.Watch && (runtime.root.JSON || runtime.root.Fields != "") {
		return &commandError{
			Code:     "usage",
			Message:  "--watch cannot be combined with --json or --fields",
			Hint:     "Start without --watch to get one JSON document and return immediately.",
			ExitCode: 2,
		}
	}
	body := client.OptNilStartRequest{}
	if command.DurationSeconds > 0 || command.Profile != "" || command.RequestID != nil {
		var request client.StartRequest
		if command.DurationSeconds > 0 {
			request.DurationSeconds.SetTo(command.DurationSeconds)
		}
		if command.Profile != "" {
			request.Profile.SetTo(command.Profile)
		}
		if command.RequestID != nil {
			request.RequestID.SetTo(*command.RequestID)
		}
		body = client.NewOptNilStartRequest(request)
	}
	result, err := send[*client.AlarmStatusResponse](
		runtime, "start", (*client.Client).StartDaylightAlarm, body)
	if err != nil {
		return err
	}
	if err := runtime.output(result, func() error {
		return writeLines(runtime.stdout,
			fmt.Sprintf("Daylight alarm started, fading over %s.", formatDuration(result.DurationSeconds)),
			"Stop it early with: huerise stop",
		)
	}); err != nil {
		return err
	}
	if !command.Watch {
		return nil
	}
	return watchSunrise(runtime, time.Duration(result.DurationSeconds)*time.Second)
}

func (stopCommand) Run(runtime *Runtime) error {
	_, err := fetch[*client.StopDaylightAlarmNoContent](runtime, "stop", (*client.Client).StopDaylightAlarm)
	if err != nil {
		return err
	}
	return runtime.output(map[string]any{"stopped": true}, func() error {
		return writeLines(runtime.stdout, "Stopped. The lights stay where they are.")
	})
}

type runsCommand struct {
	Get runGetCommand `cmd:"" help:"Get the current state of a run."`
}
type runGetCommand struct {
	ID uuid.UUID `arg:"" name:"run-id"`
}

func (command runGetCommand) Run(runtime *Runtime) error {
	run, err := send[*client.RunResponse](runtime, "get run", (*client.Client).GetAlarmRun, client.GetAlarmRunParams{RunID: command.ID})
	if err != nil {
		return err
	}
	return runtime.output(run, func() error { return writeLines(runtime.stdout, fmt.Sprintf("Run %s is %s.", run.RunID, run.State)) })
}
