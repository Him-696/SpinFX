# SpinFX release checklist

1. Compare the previous tag with the tested commit. Check direct commits as well as merged pull requests. GitHub's **Generate release notes** groups labelled pull requests using [release.yml](release.yml).
2. Match the app version in the manifest and runtime. Start the [app changelog](../spinfx/CHANGELOG.md) with a level-two heading containing just the version. Use a tag prefixed with `v` on the tested commit. Mark beta and candidate builds as pre-releases.
3. Use the outline below. Delete empty sections. Name the control or screen, explain what changed for users and put breaking changes before routine updates. Distinguish simulations from physical tests.
4. Build downloads from the tagged source. Check for personal settings and private files, test the ZIP and generate SHA256SUMS.txt. Attach the files to **Releases**. Check each download link and digest and update the [release index](../README.md#releases-and-downloads).
5. Check the Home Assistant update workflow on each supported branch. Publishing a GitHub release alone does not update an installed app.

## Release outline

```markdown
SpinFX VERSION · Main feature

One sentence explaining what users can do now and where to try it.

[Install on Home Assistant OS](https://github.com/Him-696/SpinFX#install-on-home-assistant-os) · [Update an existing app](https://my.home-assistant.io/redirect/updates/)

> [!IMPORTANT]
> Back up SpinFX and its data. Include any migration or rollback steps here.

## Added

- New capability and where to find it.

## Changed

- Previous behaviour and what users will see now.

## Fixed

- Symptom, when it occurred and how to verify the fix.

## Known issues

- Remaining limitations, affected setups and any workaround.

## Downloads

[Versioned ZIP](ZIP_URL) · [Guide](GUIDE_URL) · [Checksums](CHECKSUMS_URL)

[Test results](RESULTS_URL) · [Full changelog](COMPARE_URL) · [Report an issue](https://github.com/Him-696/SpinFX/issues/new/choose)
```
