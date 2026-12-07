# Data

## Source and collection

All values come from the public asset pages of the RWA.xyz platform (https://app.rwa.xyz). They were recorded manually from each asset's charts and its Key Facts / Market Data panel, between 2 and 6 October 2026.

- **September 2026 values** (`sep_*` columns and the network file) come from the monthly chart breakdowns by network.
- **Summary values** (`now_*` columns) come from the Key Facts / Market Data panel, as of 6 October 2026. RWA.xyz computes the 30-day fields in that panel over a trailing window. The main scores use only `now_monthly_transfer_count` from this panel; the other summary fields are used in a robustness check.

## Files

| File | Rows | Contents |
|---|---|---|
| `assets_september_2026.csv` | 10 (9 RWAs + USDC benchmark) | One row per asset: descriptive fields, September 2026 totals (`sep_*`) and the 6 October 2026 summary (`now_*`). |
| `networks_september_2026.csv` | 78 | One row per asset × network: TVL, holders, September active addresses, September transfer volume. Used for the chain HHIs. |
| `fund_flows_september_2026.csv` | 10 | September 2026 mints and burns, and gross primary flow relative to September transfer volume. |
| `nav_reference_points.csv` | 17 | Reference NAV points from the NAV history charts and the 6 October summary. Not used in any score. |

## Checks

1. **Sum check.** Wherever the platform reports a total (TVL, holders, transfer volume), the per-network values add up to it. The largest difference is $1.76, from rounding to whole dollars.
2. **Double entry.** Breakdowns with no reported total (monthly active addresses, single-network transfer volume) were recorded twice and compared.
3. **Fund flows.** For 8 of 10 assets, mints minus burns equals the net flow reported by the platform. HLSCOPE and STAC had burns only in September, so no net is reported.

## Conventions

- A value shown as "—" or "$< 0.001" is recorded as `0`.
- A blank cell in `networks_september_2026.csv` means the platform's breakdown for that month did not list the network. A value shown on the platform as "—" or 0 is recorded as `0` (for example, the active addresses of BUIDL on Aptos and of BENJI on Solana). The scoring code drops blank and zero entries before computing the HHIs, so the two give identical results.
  - **Transfer volume (26 blanks): no transfers on that network in September.** The platform reports a total transfer volume, and the per-network values add up to it (see Checks). Any volume on a blank network would break that check.
  - **Active addresses (12 blanks): no value listed, most likely zero.** The platform reports no total for monthly active addresses, so the blanks cannot be confirmed by a sum check. Eleven of them are on small deployments of the scored assets: OUSG on Polygon and Solana; USDY on Sui, Noble and Plume; HLSCOPE on TRON, Plume and Optimism; GLDx on Optimism, Arbitrum and Mantle. Seven of these networks have zero TVL, those with a listed holder count have between 1 and 6 holders, and none has transfer volume in September. The twelfth is USDC on XDC (see Known data issues). If any of these networks had a few active addresses, the asset's HHI_a would be marginally lower.
  - **Holders (4 blanks):** OUSG on Polygon, and USDY on Sui, Tempo and Noble, where the platform lists no holder value. The per-network values that are listed add up to the reported total (see Checks).
- `sep_active_addresses_sum_of_chains` is the sum across chains. An address active on two chains is counted twice.
- Snapshot dates for September levels:
  - TVL: 2 September, except BENJI, USDY and XAUT on 3 September.
  - Holders: 2 September, except HLSCOPE on 3 September and USDC on 5 September.
  - Activity (active addresses, transfer volume, fund flows): calendar September 2026.
- TVL is reported in USD, so NAV does not enter any metric. BUIDL and BENJI (and USDC) keep a constant $1.00 NAV.
- USDC is a benchmark only. Its "Total Value" is market capitalisation.
- The transfer count is the summary's monthly transfer count (trailing 30 days to 6 October 2026). The platform reports no calendar-month count, so transfer intensity and average transfer size combine this count with the September values of holders and transfer volume.

## Known data issues

- **GLDx activity.** Active addresses far exceed holders (131,024 active addresses across networks in September against 7,488 holders on 2 September; on Solana alone, 130,981 against 7,316). The 6 October summary shows the same pattern (143,853 trailing-30-day active addresses against 41,264 holders). This is consistent with DEX router or aggregator addresses being counted as active. The scoring code reports a robustness run without GLDx.
- **USDC on XDC.** The platform lists TVL ($67.6M) and holders (1,649) for USDC on XDC but no active-address value. It is recorded as blank.
- **USDY holders.** Holders are reported for 10 chains. Sui, Noble and Tempo hold TVL but have no holder value. The 10 chains sum to the reported total of 17,762.
- **Transfer volume and fund flows.** RWA.xyz transfer volume does not consistently include mints and burns. For BENJI, gross primary flow is 314 times September transfer volume. The two are therefore reported as separate measures, and nothing is subtracted.

## Sample

Nine tokenised RWAs, each with TVL on at least two networks, plus USDC as a benchmark: BUIDL, BENJI, OUSG, USTB, USDY, HLSCOPE, STAC, GLDx, XAUT.
