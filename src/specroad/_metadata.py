"""Static development metadata; importing it needs no build tooling."""

__version__ = "1.2.2"
MINIMUM_PYTHON = (3, 10)

# Declaration, not an assertion that these runtimes passed release verification.
DECLARED_CPYTHON_MINORS = ("3.10", "3.11", "3.12", "3.13", "3.14")

# The command registry needs these pins even for project-free commands.
# Keep them available without importing the optional transport package.
PATCHHARBOR_VERSION = "2.0.6"
PATCHHARBOR_PYZ = f"patchharbor-{PATCHHARBOR_VERSION}.pyz"
PATCHHARBOR_PYZ_SHA256 = "e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6"

# Pure contract identities shared by validators and bootstrap self-description.
# Keep this module free of model/evaluator imports and environment observation.
MODEL_SCHEMA_VERSION = "0.2.0"
SRX_LANGUAGE_VERSION = "1.0"

# Stable project schemas in upgrade order, also advertised by the CLI.
PLAN_SCHEMA_VERSION = "0.3.0"
SUPPORTED_SCHEMA_VERSIONS = (MODEL_SCHEMA_VERSION, PLAN_SCHEMA_VERSION)
# Public Core evaluator support; this does not register a CLI command.
SUPPORTED_SRX_VERSIONS = (SRX_LANGUAGE_VERSION,)
PYTHON_CAPABILITY_IDS = ("python.structured-request", "python.srx.evaluate", "python.authoring.proposal")
