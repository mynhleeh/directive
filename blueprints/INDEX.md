---
name: blueprints-index
description: "Catalog of architecture designs and conceptual models under blueprints/. Read to find a blueprint and check its source-trust tier."
version: 1.1.0
tags: [blueprints, index, tiers, architectures, concepts, design]
metadata:
  author: "directive"
  scope: "All system designs and conceptual models under blueprints/"
---

# Blueprints Index

Find a design or conceptual model here, then check its tier before using it as a reference. This catalog covers only documents stored under `blueprints/`. The [repository README](../README.md) defines source-trust tiers.

## Choose a Category

| Category | Contains | Default tier | Check before using |
| --- | --- | --- | --- |
| [`architectures/`](architectures/) | System and agent architectures, and multi-component designs | Tier 3 | Classify an unreviewed AI-authored draft as Tier 5 until it is corroborated. |
| [`concepts/`](concepts/) | Mental models, taxonomies, and working frameworks | Tier 5 | Promote a validated framework to Tier 3 only after empirical proof. |

A category's default tier does not override the tier recorded for an individual blueprint.

## Blueprint Catalog

### Architectures

No documents yet. The folder contains only `.gitkeep`.

### Concepts

No documents yet. The folder contains only `.gitkeep`.

## Maintenance Rules

1. Add each stored blueprint under its category heading. When adding the first entry to a category, use a table with `Blueprint`, `Tier`, `Lifecycle state`, and `Summary` columns; link the stored file from `Blueprint`.
2. Record each blueprint's source-trust tier in this catalog, not in the document or its frontmatter. Check its provenance before applying the category default or an exception.
3. Move a retired blueprint to an `archive/` subdirectory only when its historical provenance needs to be kept. Record the resulting lifecycle state in its catalog entry.
