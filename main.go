package main

import "github.com/mathisarends/huerise/internal/cli"

var version = "dev"

func main() {
	cli.Execute(version)
}
