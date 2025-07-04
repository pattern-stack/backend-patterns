"""
Catalog Context Workflows

This package contains all workflows for the catalog context.
Workflows are organized as:

- Private workflows: Used internally by the context
- Public workflows: Exposed via the workflow facade

Private workflows can be directly imported by the API facade
for immediate operations. Public workflows should only be
accessed through the workflow facade.
"""