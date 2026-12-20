# Reporting a security issue

Use [GitHub private vulnerability reporting](https://github.com/MICHO123AZ/hivetabs-graphcheck/security/advisories/new)
for sensitive reports. Include the affected version, Python version, operating
system, a minimal synthetic example and the impact. Remove credentials,
private inputs and identifying details. Please keep security details out of
public issues.

## Input boundaries

The Python tool is designed for small, trusted local JSON files. Large graphs,
long numeric strings or large denominators can consume significant time and
memory. The search node cap does not limit parsing, distance validation or
memory use. Avoid exposing the CLI directly to untrusted uploads.

The demonstration uses fixed local examples. It does not need your input
files. For ordinary solver disagreements, use the public issue templates
with a minimal example you have permission to publish.
