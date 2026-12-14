# Reporting a security issue in NEXORA OS

This is a one-person project in developer preview. There is no bug bounty and no
guaranteed response time, but security reports are taken seriously.

- Open a private report through GitHub's "Report a vulnerability" on
  https://github.com/AshrafSharif953/nexora-os (Security tab), or
- open an issue if the report is not sensitive.

Please include: the ISO version, how you booted it (hardware or VM), what you did,
and what happened. Do not include personal data or credentials.

What is in scope: the NEXORA build configuration, the branding hooks, NEXORA's own
applications, and anything in this repository that weakens a default Debian install.

What is out of scope: vulnerabilities in Debian packages themselves (report those
to Debian), and issues that require an already-root shell.

A known limitation, stated plainly: the ISO does not yet ship a configured
firewall, AppArmor is not enforcing, and there is no disk encryption unless you
enable it in the installer.
