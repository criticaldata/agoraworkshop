# V3 technical refinement: methods, results and interpretation

## P1-F04. Execution under injected faults

Caption. Both Phase 0 mock runs scheduled 25 opportunities. Panel A distinguishes completed opportunities (colored) from invocation attempts (light extent); the dotted line marks equal planned exposure. Panel B classifies the four opportunities affected by at least one failed attempt. Panel C gives differences relative to the clean mock. Event entries, context references and message deliveries are different units, not additive components of one overhead measure.

Methods. Counts were derived from the structured exports of the two earlier mock executions. Attempt amplification is the number of invocation attempts divided by scheduled opportunities. Recovery is computed only among distinct opportunities associated with failed attempts; reattempts do not add opportunities. Percentage change in each ledger quantity uses the corresponding clean-run count.

Results. At equal planned exposure, attempts increased from 25 to 30 (1.00 to 1.20 per opportunity; +20.0%) and completed opportunities shifted from 25/25 to 24/25. Six failed attempts affected four distinct opportunities; three recovered and one exhausted its retry budget. Events increased from 273 to 293 (+20; +7.3%) and context references from 272 to 326 (+54; +19.9%). Deliveries decreased from 108 to 103 (−5; −4.6%).

Discussion. Failure handling can increase invocation and record volume while delivery and completion decline. These comparisons are descriptive results from two distinct mock executions. The event and context differences do not measure computational cost, latency or token use and cannot isolate the marginal contribution of retries. Keep the named historical live audit of 0/437 separate.

## P1-F05. Validation across implementation boundaries

Caption. Panel A reports rejection of invalid T0 inputs before disclosure and public discussion. The probes cover four classes—null, empty, whitespace-only and nonconforming content—across all four conditions. Panel B gives the separate engineering validation denominators. These are synthetic fixture and software test results, not pilot observations.

Results. The tested public master prevented progression in 0/16 probes; the tested integrated implementation prevented progression in 16/16. Invalid inputs are the umbrella class; malformed content is only one subtype.

Discussion. Correct t0 admission is a precondition for interpreting subsequent discussion. This result does not establish the implementation used for retained workshops or the fate of any observed t0 response.

## Evidence boundaries

The November 15 source-dependent revisions remain separate. Do not treat an unavailable source handoff as verified evidence. This technical edition neither updates case-level records nor republishes superseded workshop synopses. P1-F06 and P2-F05 are not estimated.
