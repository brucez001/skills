# Merged PR descriptions

These bodies merged, and are set here in the sections from
[Body](../SKILL.md#body). Their wording is kept, apart from small edits to
fit the sections. Product names, tickets and repositories are swapped for
generic ones. Titles are shown without the project's prefix. URLs are
shortened, and `<screenshot>` / `<video>` mark attached media. Match their
density, not their exact wording.

## Contents

- Small fix
- Bug with a non-obvious cause
- Feature with deliberate scope
- Component or design-system change
- Data-source change with a merge dependency
- Feature behind a flag
- Stacked PR
- Drafts set beside the merged version

## Small fix

`Avoid duplicate transaction error toasts`

```markdown
## Summary
Commit errors on the review screen no longer show two toasts.

Fixes [ABC-1570](<url>).

## Changes
The shared mutation hook already displays commit errors. Remove the review screen's duplicate toast while preserving form reset and native-payment failure handling.
```

`Persist selected token across trade tabs`

```markdown
## Summary
Selected token now persists across the Buy/Sell/Convert tabs in the Trade panel.

[ABC-1534](<url>)

## Screenshots
<video>

## Cause
The trade tabs were resetting their flow stores on unmount, so switching tabs dropped the selected token back to its sorted default.

## Changes
Selections are now recorded in a shared `tradeStore.selectedCrypto` and adopted by each tab; Sell/Convert adopt only when the token has a non-zero balance (matching their coin lists).
```

## Bug with a non-obvious cause

`Fix extra spacing on Android header`

```markdown
## Summary
Android native headers rendered one status bar too tall.

## Cause
The edge-to-edge in the app was half in and half out. The company Expo template omits the stock `edgeToEdgeEnabled=true`, and `edgeToEdgeEnabled: false` in `app.config.js` is ignored by prebuild. So `react-native-keyboard-controller` pushed the content below the status bar as if the app wasn't edge-to-edge. `react-native-screens` padded the header as if it was. The same status bar gap was added twice.

## Changes
- Set `edgeToEdgeEnabled=true` in `plugins/gradle-properties.js`.
- Remove `edgeToEdgeEnabled: false` from `app.config.js`.
- Drop `statusBarTranslucent` and `navigationBarTranslucent` from `KeyboardProvider`; edge-to-edge forces both on.

## Testing
Verified on an API 37 emulator: the header is 56dp below the status bar.
```

`Make update/biometrics redirects mutually exclusive`

```markdown
## Summary
Fixes the launch crash behind [ABC-1969](<url>).

## Cause
When the app version is below the server minimum and biometric app lock is due at the same time, the two navigation effects in `useProtectedSetup` redirect against each other (`/update` ⇄ `/biometrics`) forever, tripping React's max update depth and crashing the app on launch.

## Changes
Merged the two redirects into one effect so they can never ping-pong.
```

`Load token SVG icons in one batch`

```markdown
## Summary
Since #1311, opening the app on a release iOS build could leave Portfolio, token icons and the blog loading until the user switched tabs, even though their data had already arrived.

## Cause
Restoring SVG icons from AsyncStorage, not fetching them from the CMS. Each of the ~75 SVG icons had its own query, and on a cold launch they all restored and parsed their stored markup at once, each resolving as a separate update. That burst blocked other screen updates until a tab switch.

## Changes
- Load all SVG icons in one shared query instead of one query per icon. Every icon still restores from AsyncStorage (or fetches from the CMS if not stored), but the results land in a single update, and each icon reads its own entry by URL. PNG icons and web are unchanged.
- If an icon is missing from the cached catalog, it refetches when it mounts rather than waiting for the 5-minute stale time, so newly published icons appear.
```

## Feature with deliberate scope

`Add pull-to-refresh on markets route`

```markdown
## Summary
Adds pull-to-refresh to `/markets` ([ABC-1451](<url>)), reusing the existing `useScreenRefetch` pattern from Home/Portfolio.

## Changes
**Refreshes on pull (higher importance):**
- Crypto carousel
- Bundles carousel
- Large Cap card — value / % change

**Left out (on purpose):**
- Fear & Greed, Bitcoin Dominance
- Discover More, AI insights, Large Cap sparkline/title

## Also fixed
`DeleteSecurityFactorBottomSheet` showing '/n' in text.
```

## Component or design-system change

`Update web modal size and header`: the sizes stay because matching
Figma is the decision being reviewed.

```markdown
## Summary
Brings the web modal chrome in line with the [Figma spec](<url>).

## Screenshots
<screenshot>

## Changes
- **Surface** — 540px wide (was 420), 24px radius, new shadow. Height is unchanged: 800 capped at `85vh`, with `height="auto"` still the per-modal opt-out.
- **Header** — The header now owns the close button, so back and close share one layout. Both are transparent by default with a hover background.
- **Focus** — `focusFirstElementOnOpen` now defaults to false, so the focus ring no longer lands on the close button. Modals that need an autofocused input opt in.
```

`Redesign TabTrack component` (+636/−213): a summary sentence, one
adoption line and media are enough.

```markdown
## Summary
Adds `TabTrack`, the shared segmented control from the Trade Review Figma ([Tab Track](<url>)).

## Screenshots
<video>
<video>

## Changes
Moves the trade and bundle tab bars onto `TabTrack`.
```

## Data-source change with a merge dependency

`Fetch indices and bundle categories from CMS app routes`

```markdown
> [!IMPORTANT]
> Depends on [acme/cms#149](<url>), which adds these routes. Merge that first.

## Summary
Following acme/cms#147 (comment), indices and bundle categories now load from the CMS's app routes (`/api/app/v1/indices`, `/api/app/v1/bundle-categories`) instead of the Strapi collections.

## Changes
- One request per locale returns every index keyed by `indexId`; a missing index resolves to `null`.
- Bundle categories come back as `{ slug, title, kinds }`, so the client-side mapping is gone.
- The CMS handles the locale fallback, so the second request is gone.

## Usage
All CMS requests, including token icons, go through `fetchCms`. It returns `null` on 404, times out after 10s, and reports other failed responses to Sentry.
```

## Feature behind a flag

`Bring back API withdrawals`

```markdown
## Summary
API withdrawals to saved address-book items are back, behind the `externalWithdrawal` flag.

(ticket url)

## Screenshots
<video>

## Changes
- Restore API withdrawal status data and feature gating for saved address-book items.
- Add the Advanced API Withdrawals entry, request form, status display, and approved-item API badge on web and mobile.
- Add dedicated request mutation handling with 2FA challenge support.

## Testing
- Enable `externalWithdrawal` flag
- Save an address book item, and submit the request
- Go to admin "/admin/compliance_responses" to approve or reject the request
```

## Stacked PR

`Migrate toasts to the v2 module`

```markdown
> [!IMPORTANT]
> Stacked on #1228. Merge that first.

## Summary
Moves every toast onto the `@tamagui/toast/v2` module singleton. This is a separate PR because it touches many files with further simplification of how toasts are called.

## Changes
- Replace every `useToastController().show()` call with the v2 singleton.
- Remove the v1 bridge, `ToastProvider`, `ToastController` and the `toastsRef` boilerplate.
- Drop `setTimeout` toast delays, which are obsolete now that toasts are window-anchored.
```

## Drafts set beside the merged version

The agent drafts below are fenced as `text` because they are what not to
write.

### `Show back button in send/deposit flows with pre-selected token`

The agent draft had a 2,000-character body:

```text
## Summary
Follow-up to ABC-1427 (#1071).
When the send flow is entered from a crypto account screen the token is pre-selected, so the modal opens directly on the first screen (`send-method`). Because both platforms hide the back button ... only the close (X) button.
This change shows a back button ... Pressing it returns the user to the crypto account screen (dismisses the modal).
### Mobile
`apps/mobile/src/app/(protected)/send/send-method.tsx` — when `send-method` is the first screen ... render a `BackButton` ...
### Web
`apps/web/src/modals/Send/Send.tsx` — show the back button when `index > 0` or ...
## Tests
- Web Playwright: assert back button is visible ... (`portfolio/send.spec.ts`, ...)
- Mobile Maestro: assert back button is visible ... (`navigate-to-send.yaml`).
## Validation
- `tsc --noEmit` clean
- `biome check` clean
- `semgrep` clean
Closes ABC-1549
_Created with Jarvis Code._
```

The merged version:

```markdown
## Summary
Shows a back button in the send and deposit crypto flows when a token is pre-selected (e.g. opened from a product/crypto account page), returning the user to the crypto list. Previously the first screen only had a close button.

Fixes ABC-1549.

## Screenshots
<video>

## Changes
- When the flow opens on its first screen, that screen renders `BackButton`, which dismisses the modal back to the crypto list.
- From the home page the crypto list is still shown first and the back button appears on the next screen, as before.
```

The merged version drops the per-platform sections, test inventory, check
results and footer. It keeps the behaviour and the one case that stays the
same.

### `Fix stale account valuation after trades`

The agent draft had `Summary`, `Why`, `Reproduction and validation` and `Scope`
sections, about 2,100 characters in all. It included lines like these:

```text
- Reproduced on an iOS simulator using an isolated seeded backend and XRP → DOGE (VVV was unavailable in the simulator).
- ... No production funds were used; no fault-injection code is included.
- Previously validated on this implementation: Relay compilation, Biome, React checks, and root typecheck. Web ESLint could not run because its executable is absent from the available installation.
## Scope
No UI or channel logic changes and no additional request. Independent pull-to-refresh recovery and pruning stale valuation map entries remain separate follow-ups.
```

The merged version:

```markdown
## Summary
Account valuation stays unchanged after a trade. E.g. After selling $20 BTC, BTC balances drop but the valuation remains the same.

## Cause
The post-trade refresh updated account balances but omitted the grouped balances used by the pricing service, leaving asset valuations calculated from pre-trade quantities when subscription updates were missed.

## Changes
Refresh `accountGroups` and bundle balances in the existing post-trade query so the pricing service uses current quantities even when subscription updates are missed.

## Testing
Verified against a seeded local backend.
```

The merged version replaces the mechanism-first summary with a user-visible
symptom and its example, and cuts validation to one line.
