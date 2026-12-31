# SpinFX release checklist

1. Compare the previous tag with the tested commit. Check direct commits as well as merged pull requests. GitHub's **Generate release notes** groups labelled pull requests using [release.yml](release.yml).
2. Match the app version in the manifest and runtime. Start the [app changelog](../spinfx/CHANGELOG.md) with a level-two heading containing just the version. Use a tag prefixed with `v` on the tested commit. Mark beta and candidate builds as pre-releases.
3. Use the outline below. Delete empty sections. Name the control or screen, explain what changed for users and put breaking changes before routine updates. Distinguish simulations from physical tests.
4. Build downloads from the tagged source. Check for personal settings and private files, test the ZIP and generate SHA256SUMS.txt. Attach the files to **Releases**. Check each download link and digest and update the [release index](../README.md#releases-and-downloads).
5. For every major release, update **both** existing Home Assistant app repositories in the same release operation. Keep the original slug and branch names. Put the same tested `spinfx/` directory, including the new version and upgrade notes, on `main` (1.3 users) and `candidate-1.4.0` (1.4 users). Preserve each branch's other files. The Supervisor reads each branch directly.
6. Verify **Home Assistant update checks** on both branches before publishing. On release, the read-only check compares both feeds with the tagged app and tests the update from each earlier version. A missing branch, conflicting version or different build needs human review. Correct the delivery before announcing the update, then rerun the check.
7. Use the upgrade link in the notes and explain any required backup. Marketplace distributes **SpinFX Companion** separately. Validate Companion changes before publishing its matching integration release. Name supported app versions, including any beta suffix, and avoid suggesting a second repository install.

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
