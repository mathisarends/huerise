package commands

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strings"

	"github.com/mathisarends/huerise/cli/internal/client"
	"github.com/mathisarends/huerise/cli/internal/huerise"
	"github.com/ogen-go/ogen/validate"
)

type commandError struct {
	Code     string
	Message  string
	Hint     string
	Status   int
	ExitCode int
}

func (e *commandError) Error() string { return e.Message }

type apiProblem struct {
	Code   string `json:"code"`
	Title  string `json:"title"`
	Status int    `json:"status"`
	Detail string `json:"detail"`
	Issues []struct {
		Location string `json:"location"`
		Message  string `json:"message"`
	} `json:"issues"`
	Errors []struct {
		Pointer   string `json:"pointer"`
		Parameter string `json:"parameter"`
		Detail    string `json:"detail"`
	} `json:"errors"`
}

func apiFailure(operation string, response any) error {
	if unauthorized, ok := response.(*client.AuthenticationRequiredProblemHeaders); ok {
		response = &unauthorized.Response
	}
	body, err := json.Marshal(response)
	if err == nil {
		if failure := problemFailure(body, 0); failure != nil {
			return failure
		}
	}
	return fmt.Errorf("unexpected %s response %T", operation, response)
}

func problemFailure(body []byte, status int) *commandError {
	var problem apiProblem
	if json.Unmarshal(body, &problem) != nil || problem.Code == "" || problem.Status < 400 || problem.Status > 599 {
		return nil
	}
	if status == 0 {
		status = problem.Status
	}
	message := problem.Detail
	if message == "" {
		message = problem.Title
	}
	if message == "" {
		message = http.StatusText(problem.Status)
	}
	failure := &commandError{Code: problem.Code, Message: message, Status: status, ExitCode: 1}
	switch {
	case status == http.StatusUnauthorized || status == http.StatusForbidden:
		failure.ExitCode = 3
		failure.Hint = "Check HUERISE_API_KEY, or pass --api-key."
	case status == http.StatusUnprocessableEntity:
		failure.ExitCode = 2
		issues := make([]string, 0, len(problem.Issues)+len(problem.Errors))
		for _, issue := range problem.Issues {
			issues = append(issues, issue.Location+": "+issue.Message)
		}
		for _, issue := range problem.Errors {
			location := issue.Pointer
			if location == "" {
				location = issue.Parameter
			}
			issues = append(issues, location+": "+issue.Detail)
		}
		failure.Hint = strings.Join(issues, "; ")
	}
	return failure
}

func normalizeError(err error) error {
	var statusErr *validate.UnexpectedStatusCodeError
	if !errors.As(err, &statusErr) {
		return err
	}
	message := http.StatusText(statusErr.StatusCode)
	if statusErr.Payload != nil && statusErr.Payload.Body != nil {
		body, readErr := io.ReadAll(statusErr.Payload.Body)
		statusErr.Payload.Body = io.NopCloser(bytes.NewReader(body))
		if readErr == nil {
			if failure := problemFailure(body, statusErr.StatusCode); failure != nil {
				return failure
			}
			var payload struct {
				Detail any `json:"detail"`
			}
			if json.Unmarshal(body, &payload) == nil && payload.Detail != nil {
				switch detail := payload.Detail.(type) {
				case string:
					message = detail
				default:
					if encoded, marshalErr := json.Marshal(detail); marshalErr == nil {
						message = string(encoded)
					}
				}
			}
		}
	}
	code, exitCode, hint := "api", 1, ""
	if statusErr.StatusCode == http.StatusUnauthorized || statusErr.StatusCode == http.StatusForbidden {
		code, exitCode = "auth", 3
		hint = "Check HUERISE_API_KEY, or pass --api-key."
	}
	return &commandError{Code: code, Message: message, Hint: hint, Status: statusErr.StatusCode, ExitCode: exitCode}
}

func writeError(writer io.Writer, outputJSON bool, err error) int {
	err = normalizeError(err)
	code, message, hint, status, exitCode := "error", err.Error(), "", 0, 1
	var commandErr *commandError
	var configErr *huerise.ConfigError
	switch {
	case errors.As(err, &commandErr):
		code, message, hint, status = commandErr.Code, commandErr.Message, commandErr.Hint, commandErr.Status
		if commandErr.ExitCode != 0 {
			exitCode = commandErr.ExitCode
		}
	case errors.As(err, &configErr):
		code, message, exitCode = "missing_config", configErr.Message, 2
		hint = configErr.Hint
		if hint == "" {
			hint = "Set HUERISE_API_KEY in the environment or dotenv file."
		}
	}
	if outputJSON {
		details := map[string]any{"code": code, "message": message}
		if hint != "" {
			details["hint"] = hint
		}
		if status != 0 {
			details["status"] = status
		}
		encoder := json.NewEncoder(writer)
		encoder.SetIndent("", "  ")
		_ = encoder.Encode(map[string]any{"error": details})
		return exitCode
	}
	_, _ = fmt.Fprintf(writer, "Error: %s\n", message)
	if hint != "" {
		_, _ = fmt.Fprintf(writer, "Hint: %s\n", hint)
	}
	return exitCode
}
