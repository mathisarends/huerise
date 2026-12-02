package cli

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"os/signal"
	"slices"
	"strconv"
	"syscall"
	"text/tabwriter"
	"time"

	"github.com/mathisarends/huerise/internal/profile"
	"github.com/spf13/cobra"
)

const startBrightness = "1"

// The bridge throttles group commands to roughly one per second, so the fade
// recall waits for the dim recall to land instead of racing it.
const settleDelay = time.Second

type deps struct {
	huego func() (Huego, error)
	now   func() time.Time
	sleep func(context.Context, time.Duration) error
}

func Execute(version string) {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	root := newRoot(version, deps{huego: findHuego, now: time.Now, sleep: sleep})
	cmd, err := root.ExecuteContextC(ctx)
	if err != nil {
		stop()
		os.Exit(report(os.Stderr, err, wantsJSON(cmd, os.Args[1:])))
	}
}

func newRoot(version string, d deps) *cobra.Command {
	root := &cobra.Command{
		Use:           "huerise",
		Short:         "Wake up with a sunrise on Philips Hue, driven by huego",
		Version:       version,
		SilenceUsage:  true,
		SilenceErrors: true,
	}
	root.PersistentFlags().Bool("json", false, "machine-readable output")
	root.PersistentFlags().String("config", "", "profiles file (default $HUERISE_CONFIG or <config dir>/huerise/profiles.yml)")
	root.SetFlagErrorFunc(func(_ *cobra.Command, err error) error { return usageError{err} })
	root.AddCommand(newStart(d), newProfiles())
	return root
}

func newStart(d deps) *cobra.Command {
	cmd := &cobra.Command{
		Use:   "start [profile]",
		Short: "Dim the profile's scene to 1% and let the bridge fade it in",
		Long: "Recalls the scene at 1% brightness, then recalls it again with the profile's\n" +
			"duration so the bridge fades every light to its stored scene state. huerise\n" +
			"exits right away; any other command to those lights ends the fade.",
		Args: cobra.MaximumNArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			selected, err := selectProfile(cmd, args)
			if err != nil {
				return err
			}
			if cmd.Flags().Changed("duration") {
				selected.Duration, _ = cmd.Flags().GetDuration("duration")
				if err := profile.ValidDuration(selected.Duration); err != nil {
					return usageError{fmt.Errorf("--%w", err)}
				}
			}
			huego, err := d.huego()
			if err != nil {
				return err
			}
			ctx := cmd.Context()
			if err := activate(ctx, huego, selected.Scene, "--brightness", startBrightness, "--transition", "0"); err != nil {
				return err
			}
			if err := d.sleep(ctx, settleDelay); err != nil {
				return err
			}
			if err := activate(ctx, huego, selected.Scene, "--transition", seconds(selected.Duration)); err != nil {
				return err
			}
			return writeStarted(cmd, selected, d.now().Add(selected.Duration))
		},
	}
	cmd.Flags().Duration("duration", 0, "fade duration for this run, such as 20m")
	return cmd
}

func newProfiles() *cobra.Command {
	return &cobra.Command{
		Use:   "profiles",
		Short: "List the configured profiles",
		Args:  cobra.NoArgs,
		RunE: func(cmd *cobra.Command, _ []string) error {
			profiles, err := loadProfiles(cmd)
			if err != nil {
				return err
			}
			defaultName := profiles.DefaultName()
			if jsonEnabled(cmd) {
				out := make([]profileJSON, len(profiles))
				for i, p := range profiles {
					out[i] = toJSON(p, p.Name == defaultName)
				}
				return writeJSON(cmd.OutOrStdout(), out)
			}
			w := tabwriter.NewWriter(cmd.OutOrStdout(), 0, 0, 2, ' ', 0)
			_, _ = fmt.Fprintln(w, "NAME\tSCENE\tDURATION")
			for _, p := range profiles {
				name := p.Name
				if name == defaultName {
					name += " (default)"
				}
				_, _ = fmt.Fprintf(w, "%s\t%s\t%s\n", name, p.Scene, p.Duration)
			}
			return w.Flush()
		},
	}
}

func activate(ctx context.Context, huego Huego, scene string, flags ...string) error {
	args := append([]string{"scene", "activate", "--json"}, flags...)
	return huego.Run(ctx, append(args, "--", scene)...)
}

func loadProfiles(cmd *cobra.Command) (profile.Profiles, error) {
	path, _ := cmd.Flags().GetString("config")
	if path == "" {
		var err error
		if path, err = profile.DefaultPath(); err != nil {
			return nil, err
		}
	}
	return profile.Load(path)
}

func selectProfile(cmd *cobra.Command, args []string) (profile.Profile, error) {
	profiles, err := loadProfiles(cmd)
	if err != nil {
		return profile.Profile{}, err
	}
	var name string
	if len(args) == 1 {
		name = args[0]
	}
	return profiles.Select(name)
}

type profileJSON struct {
	Name            string `json:"name"`
	Scene           string `json:"scene"`
	DurationSeconds int64  `json:"duration_seconds"`
	Default         bool   `json:"default"`
}

func toJSON(p profile.Profile, isDefault bool) profileJSON {
	return profileJSON{Name: p.Name, Scene: p.Scene, DurationSeconds: int64(p.Duration / time.Second), Default: isDefault}
}

func writeStarted(cmd *cobra.Command, p profile.Profile, endsAt time.Time) error {
	if jsonEnabled(cmd) {
		return writeJSON(cmd.OutOrStdout(), struct {
			Profile         string    `json:"profile"`
			Scene           string    `json:"scene"`
			DurationSeconds int64     `json:"duration_seconds"`
			EndsAt          time.Time `json:"ends_at"`
		}{p.Name, p.Scene, int64(p.Duration / time.Second), endsAt})
	}
	_, err := fmt.Fprintf(cmd.OutOrStdout(), "Sunrise %q started: %s fades in over %s, until %s.\n",
		p.Name, p.Scene, p.Duration, endsAt.Format("15:04"))
	return err
}

func jsonEnabled(cmd *cobra.Command) bool {
	enabled, _ := cmd.Flags().GetBool("json")
	return enabled
}

// Flag parsing stops at the first bad flag, which may come before --json.
func wantsJSON(cmd *cobra.Command, args []string) bool {
	return (cmd != nil && jsonEnabled(cmd)) || slices.Contains(args, "--json")
}

func writeJSON(w io.Writer, value any) error {
	encoder := json.NewEncoder(w)
	encoder.SetEscapeHTML(false)
	return encoder.Encode(value)
}

func seconds(d time.Duration) string {
	return strconv.FormatFloat(d.Seconds(), 'f', -1, 64)
}

func sleep(ctx context.Context, d time.Duration) error {
	timer := time.NewTimer(d)
	defer timer.Stop()
	select {
	case <-timer.C:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}
