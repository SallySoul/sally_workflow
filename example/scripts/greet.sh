#!/bin/sh
# A stand-in for a project's scripts, so that the example's CI has a shell job.
set -eu
exec python3 -c 'from src.greet import greet; print(greet("world"))'
