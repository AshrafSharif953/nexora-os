# packages/ — NEXORA's own packages

**Status: empty.**

When NEXORA applications outgrow "copy a script into the ISO", they become real
`.deb` packages built here and served from a signed NEXORA repository. Milestone 1
ships its two applications as files staged into the ISO by
`scripts/stage-branding.sh`, which is honest but not scalable; packaging is the
next step once the base image is stable.
