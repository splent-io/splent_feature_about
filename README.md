# splent_feature_about

The `about` feature of a [SPLENT](https://splent.io) product line.

A SPLENT feature is a Python package that a product composes with others:
its models, routes, services, templates and hooks are registered when the
product starts. What this feature provides and requires is listed in the
`[tool.splent.contract]` section of `pyproject.toml`, which
`splent feature:contract --write` keeps in sync with the source.

## What it does

The About page of the organisation. `/about` shows the published sections
in their order, each one with an anchor named after its slug. A section
that is not published stays out of the page.

The panel manages the sections at `/admin/about`, where they are added,
edited, moved up or down and deleted. `ABOUT_NAV_LABEL` renames the main
navigation entry, which reads "About" when it is left empty.

## Access

`/about` is public. The screens under `/admin/about` open to accounts with
the `admin` or `staff` role, and the sidebar shows their link to those
accounts only. Any other signed-in account gets 403, and a visitor who is
not signed in is sent to the login page.

A product cannot change these roles. No setting reads them, and a
refinement can override the templates and the sidebar hook but not the
gate on these routes, so opening the screens to another role takes a change
to this feature.

## Use it in a product

```bash
splent feature:add splent_feature_about
```

## Develop

```bash
splent feature:test splent_feature_about
splent feature:contract splent_feature_about
```

## Release

```bash
splent feature:release splent_feature_about --dry-run --bump patch
splent feature:release splent_feature_about
```

The first command rehearses the release and changes nothing. The second
publishes it to the git forge and to PyPI, and a PyPI version is permanent.
