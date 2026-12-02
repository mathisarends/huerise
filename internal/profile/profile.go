package profile

import (
	"bytes"
	"cmp"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"time"

	"go.yaml.in/yaml/v3"
)

const DefaultName = "default"

// The bridge rejects scene transitions above 6000 s with "Duration out of
// range", which would leave the lights stuck at the 1% start.
const MaxDuration = 100 * time.Minute

var errDuration = errors.New("duration must be positive and at most 100m, such as 30m")

func ValidDuration(d time.Duration) error {
	if d <= 0 || d > MaxDuration {
		return errDuration
	}
	return nil
}

var validName = regexp.MustCompile(`^[a-zA-Z0-9_-]+$`)

type Profile struct {
	Name     string
	Scene    string
	Duration time.Duration
}

type Profiles []Profile

type document struct {
	Profiles map[string]struct {
		Scene    string `yaml:"scene"`
		Duration string `yaml:"duration"`
	} `yaml:"profiles"`
}

type NotConfiguredError struct{ Path string }

func (e *NotConfiguredError) Error() string {
	return fmt.Sprintf("no profiles at %s; create it or pass --config", e.Path)
}

type InvalidError struct {
	Path   string
	Reason string
}

func (e *InvalidError) Error() string { return fmt.Sprintf("%s: %s", e.Path, e.Reason) }

type NotFoundError struct {
	Name      string
	Available []string
}

func (e *NotFoundError) Error() string {
	if e.Name == "" {
		return "several profiles and none named \"default\"; name the profile to start"
	}
	return fmt.Sprintf("no profile named %q", e.Name)
}

func DefaultPath() (string, error) {
	if path := os.Getenv("HUERISE_CONFIG"); path != "" {
		return path, nil
	}
	dir, err := os.UserConfigDir()
	if err != nil {
		return "", err
	}
	return filepath.Join(dir, "huerise", "profiles.yml"), nil
}

func Load(path string) (Profiles, error) {
	data, err := os.ReadFile(path)
	if errors.Is(err, fs.ErrNotExist) {
		return nil, &NotConfiguredError{Path: path}
	}
	if err != nil {
		return nil, err
	}
	profiles, err := parse(data)
	if err != nil {
		return nil, &InvalidError{Path: path, Reason: err.Error()}
	}
	return profiles, nil
}

func parse(data []byte) (Profiles, error) {
	var doc document
	decoder := yaml.NewDecoder(bytes.NewReader(data))
	decoder.KnownFields(true)
	if err := decoder.Decode(&doc); err != nil && !errors.Is(err, io.EOF) {
		return nil, err
	}
	if len(doc.Profiles) == 0 {
		return nil, errors.New("define at least one profile under \"profiles\"")
	}
	profiles := make(Profiles, 0, len(doc.Profiles))
	for name, raw := range doc.Profiles {
		if !validName.MatchString(name) {
			return nil, fmt.Errorf("profile %q: names may only contain letters, digits, '-' and '_'", name)
		}
		if raw.Scene == "" {
			return nil, fmt.Errorf("profile %q: scene is required", name)
		}
		duration, err := time.ParseDuration(raw.Duration)
		if err != nil || ValidDuration(duration) != nil {
			return nil, fmt.Errorf("profile %q: %w", name, errDuration)
		}
		profiles = append(profiles, Profile{Name: name, Scene: raw.Scene, Duration: duration})
	}
	slices.SortFunc(profiles, func(a, b Profile) int { return cmp.Compare(a.Name, b.Name) })
	return profiles, nil
}

func (p Profiles) DefaultName() string {
	if len(p) == 1 {
		return p[0].Name
	}
	return DefaultName
}

func (p Profiles) Select(name string) (Profile, error) {
	wanted := name
	if wanted == "" {
		wanted = p.DefaultName()
	}
	for _, profile := range p {
		if profile.Name == wanted {
			return profile, nil
		}
	}
	available := make([]string, len(p))
	for i, profile := range p {
		available[i] = profile.Name
	}
	return Profile{}, &NotFoundError{Name: name, Available: available}
}
