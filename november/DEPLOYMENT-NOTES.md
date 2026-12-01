# Automated Pages Deployment

Updated 30 November 2026. Publication remains automated through GitHub Actions; no manual hosting process replaces it.

## Observed Failure

Earlier October and November deployments used the existing workflow successfully. In this session, the initial Pages attempt returned a generic backend failure. A retry exposed duplicate artifact-name matches; subsequent clean runs reported no matching artifact even though the repository REST API listed the uploaded package. The official deploy action's inspected implementation uses a separate artifact lookup service. These observations identify the failing lookup path; they do not establish that GitHub changed its service or that every earlier failure had the same cause.

## Working Fix

The official upload action remains pinned. Each run attempt receives a unique package name. Both preview and main-release workflows pass the uploader's exact artifact ID to a shared helper using GitHub's Pages REST API. The same Pages-write and OIDC permissions remain in effect; no account credential, manual upload or relaxed protection is introduced.

The helper validates the artifact ID, masks the identity token, polls until explicit success, fails on terminal errors and cancels after bounded polling. Six Node tests exercise these behaviors. Both workflows run those tests before deployment. The main release workflow retains its existing source and publication verification gates.

The first successful exact-ID deployment was run `46514251385`, commit `9b5c395`. The live manifest confirmed preview `2026.11.0-preview.8`, 407 records and a 30 November cutoff. The root manifest remained October `2026.10.15`.

## Release Boundary

Pushing the November branch deploys only the isolated preview alongside the unchanged published main edition. Preparing the main-release workflow on this branch does not merge it into main, approve the November manuscript or create a release tag. Formal November promotion remains a separate decision.
# Publication-time Server Outages

The December 1 publication check encountered HTTP 500 from TIME, also visible as a publisher error page in native Chrome. The same source had a successful direct identity match in the complete, unchanged-database release audit less than 24 hours earlier.

The main publication workflow may use that committed audit only for current HTTP 500/502/503/504 responses with no readable competing title or identity conflict. It requires the exact database hash, a complete blocker-free audit younger than 24 hours, the identical source identity, and an original successful direct publisher title match. It cannot reuse a previous cache confirmation, override 403/404/410, or renew the original timestamp. The fresh report labels this `recent-audit-confirmation`, retains the current failed response, and records the original dated observations. Release validation independently checks the evidence against the committed publication audit. Scientific results are not certified by either channel.
