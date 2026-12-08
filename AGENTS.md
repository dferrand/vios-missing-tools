# Repository Guidelines

## Project Structure

The root-level KornShell scripts provide additional tools for IBM Power Virtual I/O Server (VIOS). `lssea` reports Shared Ethernet Adapter and active IP interface information. `lsnpiv` reports virtual Fibre Channel mappings and physical Fibre Channel adapter status. The intended distribution is an installable package for `updateios`. The checkout currently contains the two scripts and has no package definition or automated test suite.

## Development and Installation

Keep both tools usable by name in the `padmin` restricted shell and in the AIX shell entered through `oem_setup_env`. Use the installed commands for both shell checks so that verification also covers command discovery and permissions. When adding packaging, document the package build and `updateios` installation commands and verify installation on a VIOS test system.

## Coding Style

Keep the `#!/bin/ksh` interpreter and use syntax supported by the target AIX KornShell. Preserve explicit paths for VIOS and AIX utilities where command resolution differs between shells. Use two-space indentation for new shell blocks, quote expansions that represent a single argument, and preserve terminal-only color output when changing display code.

## Testing

Run `/bin/ksh -n lssea` and `/bin/ksh -n lsnpiv` in the AIX shell for syntax checks. On VIOS, run `lssea` and `lsnpiv` without arguments in both shells, then repeat with known adapters such as `lssea ent4` and `lsnpiv vfchost0`. Check that output matches the selected adapter and that redirected output contains no color escape sequences. Include the VIOS version and shell context in verification notes.

## Commits and Pull Requests

Use short, imperative commit subjects. Describe command behavior or packaging changes, link related issues when available, and report which shell and installation checks you ran.
