# Development

```sh
go build ./...
go test ./...
go vet ./...
gofmt -l .
```

CI runs the same checks on Linux and Windows.

The CLI calls the `huego` binary rather than importing huego, because huego's
client lives in an `internal` package. Tests replace the binary with a fake
that records its arguments.

## Releases

Push a tag such as `v0.3.0`. The release workflow runs the tests, builds
archives for Linux, macOS and Windows on AMD64 and ARM64 with GoReleaser,
publishes them with `checksums.txt` to a GitHub release, and attests them.

```sh
git tag -a v0.3.0 -m "Huerise 0.3.0"
git push origin v0.3.0
```
