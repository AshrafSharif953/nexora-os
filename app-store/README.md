# app-store/ — the NEXORA application store

**Status: not started.**

Planned shape:

- A thin front end over real package sources: Debian repositories first, then a
  NEXORA repository (`packages/`) for our own applications.
- Flatpak as the sandboxed channel for third-party desktop apps.
- Arabic categories and descriptions, offline-friendly.

Not in milestone 1: a store needs a signed repository, a review policy and a
package pipeline. Shipping a store UI without those would be a mockup.
