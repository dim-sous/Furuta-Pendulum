# Review of the three documents

## Verdict

1. Not ready for the developer. D:45–61 reports the developer's own answers wrongly (the "not sure" answers, two of the four permissions, a list that was promised), and the counts from the history that carry the choice and the method are wrong (D:31–32, D:130–131, W:30–33, W:68–69, P:35).
2. The proof is weaker than the pages say: a wrong default, label or condition passes all six checks; the check that the developer ticked for "the form stays the same" is missing; the one new refusal has no test; "off its default" does not make a wiring error visible; check 3 cannot see the value of a constraint.
3. The choice of design A is not carried by the page's own criterion; A was built and B only outlined; B's origin is misdescribed; five losses of A are not listed; nothing is removed, although the developer asked for it and allowed it.
4. Steps 2.4 and 2.5 gain no place; step 2.2 changes two things at once; the piece "by hand" is a whole pull request; the 62 saved simulations and the recipe of the twelve comparison simulations have no home that git keeps.
5. The three documents disagree: P:159 still describes the old design B, W:171–172 names a section that does not exist, W:175 says that every fact was checked. The walkthrough tells steps 3, 5, 6 and 8 and does not show them, and its answer 1 contradicts its own question.

## A. Facts

Versions reviewed, by md5 and time of the file: D = the pendulum's `docs/design/02-the-nmpc-settings.md`, 292 lines, `47baa3a0`, 00:22:33; its drawing `12eff6f6`; P = project-notes' `furuta/redesign-plan.md`, 202 lines, `de2cc8d7`, 00:00:39; its map `4a8bc109`; W = `furuta/design-walkthrough.md`, 225 lines, `4e8a11bd`, 00:22:47. D, its drawing and W were rewritten while this review ran; every line number below is of these versions, read whole after the rewrite. P was not rewritten and now contradicts D (A101).

Method: reading, `grep`, `wc`, `git log`, `git show`, `git diff`, and Python over text and JSON. Nothing was run: no test, no simulation, no CasADi. No web and no outside service: the GitHub issues were not read, and every book or paper is judged from memory. "main" is the pendulum at `5aba62f`. "proto" is `/tmp/claude-1000/s/866681969438/scratchpad/redesign/proto/repo`. "FACTS n" is fact n of `spikes/FACTS.md`. "The second designer's proposal" is `designs/delete_first.md`. The developer's answers are read from the parent session's record, with their times in UTC.

| Document and line | The claim | Verdict | Evidence | The correction |
|---|---|---|---|---|
| A1 · D:3 | read on main at `5aba62f` | TRUE | `git log -1` gives `5aba62f`; `git status` shows only the two untracked design files | none |
| A2 · D:5–6, D:109, P:6, W:3–4, W:13–14, W:98 | the developer's words, quoted | TRUE | each is in the developer's messages of 2026-12-28 | none |
| A3 · D:7–8 | "no code is written before that" | FALSE | D:258 says that steps 2.1 and 2.2 were built; proto holds commits `215abd4` and `d106ced` | "no code enters the repository before that" |
| A4 · D:20, D:26–29, W:52–54 | the prediction horizon: four places besides the use; lines 132, 284, 23, 66 | TRUE | config.py:168; bench.py:132; bench.py:284; ocp.py:23; the use at ocp.py:66 | none |
| A5 · D:25 | the reason for 0.5 is in a comment block above the dict | TRUE | config.py:131–133 | none |
| A6 · D:31–32, W:30–31 | "Seven ... #19, #21, #27, #29, #30, #31 and #32" added or changed NMPC settings on the form | FALSE | fields `nmpc_*` were added to the form by eight: #19, #21, #27, #28 (`nmpc_preview`), #29, #30, #31, #38 (`nmpc_solver`); #44 retyped one; #32 touched no line of the form: `git diff --name-only 3a5c825^1 3a5c825` gives config.py, docs/math.md, docs/project/decisions.md | eight, with #28 and #38; #32 apart, as one default changed in config.py |
| A7 · D:32, W:31 | "No other kind of change to the code came as often." | CANNOT BE CHECKED | none of the three documents lists the kinds of change with their counts; a table of the 14 pull requests since #17 by kind would check it | give that table, or drop the sentence |
| A8 · D:32–34 | #27: three Python files and two documents | TRUE | `git diff --name-only a7f5ee7^1 a7f5ee7`: bench.py, config.py, control.py, docs/math.md, docs/project/decisions.md | none |
| A9 · D:36–37 | a setting forgotten in the mapping takes config.py's value | TRUE | bench.py:283: config.py's dict is the base and the mapping is laid over it | none |
| A10 · D:37–38 | "The developer named this outcome" | TRUE | the developer's answer "It runs with config's value" | none |
| A11 · D:38 | "No test checks that a value typed on the form reaches its block." | FALSE as wide as written | tests/test_bench.py:38–39 checks that the disturbance's settings reach the loop, and :73 that `l_pend` reaches the 3D scene; it holds for the NMPC (test_bench.py:4, "NMPC is left out") and for the EKF's 12 | "no test checks it for a setting of the NMPC or of the EKF" |
| A12 · D:40, P:34 | the EKF's 12 settings reach `estimator.ekf` "as 9 arguments in a fixed order" | FALSE in part | estimator.py:9 has 9 arguments; bench.py:300–304 packs the 12 settings into 5 of them, three lists by position and two dicts by key | "as 5 of its 9 arguments: three lists by position, two dicts by key" |
| A13 · D:41, W:82 | the 9 settings of the energy swing-up + PID and the 15 of the simulated plant "travel the same way as the NMPC's" | FALSE for 21 of the 24 | the plant's 15 go by a rule over config.py's keys (bench.py:227–232) and the six gains by a rule over `control.GAINS` (bench.py:275); only the three of the swing-up are typed again (bench.py:281). D:107 says itself "as the plant's is today" | name the three that travel by position and the 21 that go by a rule |
| A14 · D:45–52 | the four goals are the developer's | TRUE, with a gap | ticked at 18:26; each was offered "with the check that would prove it", and the checks are not on the page (B2) | add the four checks |
| A15 · D:51–52 | "Later the developer allowed the names in the form to change, and `config.py`'s rule with them." | TRUE, with a gap | at 18:48 the developer ticked four permissions; the page leaves out "Unused settings" and "The numbers" (B1) | name all four |
| A16 · D:54 | 'The developer answered "not sure" to each of them' | FALSE | B1 | B1 |
| A17 · D:56–57, P:167 | the plan "lists how often each was used"; "the list is below" | FALSE | P:171–186 gives two counts (5 and 16) and names 13 settings | the list, or "does not list" |
| A18 · D:56, P:186 | "Removing a setting is one line" | TRUE by the page's own count | the line that uses it, the maths page, the test and the name in each saved file come besides | none |
| A19 · D:77, D:100 | "about ten lines" | CANNOT BE CHECKED | design B was not built (D:234); building it would check it | "estimated" |
| A20 · D:84–86, W:93–94 | design B "is not Claude's"; the second designer "had not seen design A" and "came back with it" | FALSE in part | the second designer is an agent that Claude started; its brief names "a settings class per block" as "the obvious redesign" to argue against and hands it the 24 facts about RunLab's parts; its proposal is a design of the whole codebase, of which the page keeps the settings | B6 |
| A21 · D:93–94, P:128 | a new NMPC setting: 4 places in 3 files today, 1 place in design A | TRUE | A4; proto nmpc.py, one declaration besides the use | none |
| A22 · D:93–101 | the column of design B | CANNOT BE CHECKED | not built | head the column "estimated" |
| A23 · D:95 | a new controller in design A: "the controller's file, and one line of the form" | FALSE | bench.py also needs the choice (line 80), a condition (lines 64–69) and the branch that builds it (276–294), and a field of the record and a chart if it has them; the second designer counts seven places in two files (its section 9, S2) | head the row "the settings of a new controller" |
| A24 · D:97, D:139, P:161 | 62 saved simulations | TRUE | `ls results/simulation/*.json` counts 62 | none |
| A25 · D:98, D:142 | the setting is greyed out today | TRUE | bench.py:179–181 | none |
| A26 · D:99 | today a test of the OCP builds its settings from a dict | TRUE | tests/test_nmpc.py:23–26 | none |
| A27 · D:99, D:133 | design B needs "the whole form" | FALSE in part | D:151–152: `nmpc.problem` reads plain attributes; under B too any object with the 27 attributes does; the form is needed for the defaults | "the form's defaults" |
| A28 · D:101 | today a change of a setting edits "`config.py` and `bench.py`" | FALSE against D:93 | three files for a new NMPC setting (ocp.py:23) | make the two rows agree |
| A29 · D:107 | the plant's mapping goes by a rule today | TRUE | bench.py:227–232 | none |
| A30 · D:115–116 | the rule "When in doubt, pick the simpler option" | TRUE | the developer's global rules, "Simple first" | none |
| A31 · D:123–124 | four controllers, two not yet there | TRUE | status.md, "Your three ideas for the design" | none |
| A32 · D:126–127 | since #17, 14 pull requests changed a Python file of the root: 12 bench.py, 11 config.py, 11 control.py | TRUE | recount over `git log --first-parent --merges` | none |
| A33 · D:128–129 | "In design A a change of an NMPC setting does not touch it." | FALSE for half of the cases so far | of the eight pull requests of A6, four also changed bench.py outside the form, its helpers and the mapping, in the record, the numbers or the function that runs a simulation: #19 (2 lines), #28 (32, most of them for the arm's reference that came with `nmpc_preview`), #29 (20), #31 (6); proto bench.py names `disturbance` (192), `u_min` and `u_max` (387) and calls `nmpc.limits` (236, 370) | "unless the bench records, charts or checks the setting" |
| A34 · D:130–131 | "The seven pull requests above each changed `config.py`, the form and the NMPC's code at once." | FALSE | #32 changed config.py alone (A6); it holds for the eight of A6 | eight, without #32 |
| A35 · D:132 | `nmpc.problem(nmpc.Settings(horizon=1.0), ...)` builds one OCP | TRUE for proto | proto nmpc.py:118; FACTS 6 | none |
| A36 · D:139–140, P:192, W:124 | a file with old names is read without an error, at today's defaults | TRUE | RunLab's `from_saved`; FACTS 8; RunLab states it as intended | P:192 should say that it is intended |
| A37 · D:140–141 | "each step that renames translates the saved files in the same step" | CANNOT BE CHECKED | `.gitignore:4` ignores `results/`, so no pull request carries the files (B9) | B9 |
| A38 · D:143–144, P:193, W:126 | no condition between a setting inside a part and one outside it | TRUE | FACTS 4 and 23 | one wording in the three documents |
| A39 · D:146–147 | five headings; "RunLab writes a part's heading in this form" | TRUE, with a gap | the form "<part's label> · <group>" is RunLab's (its README:252); five is proto's choice of five groups; `terminal_weight` and `preview` also change their position on the form, which the page does not say | say that one group gives one heading, and that two settings move |
| A40 · D:148–150, D:276–277 | "one command lists every value", "every tunable" | FALSE | `furuta settings simulation` prints the 80 settings of the form (runlab/cli/__init__.py:97–116) and exists today (README.md:57); it does not print `solvers.OPTIONS`, `DT`, `MAX_TORQUE`, `RK4_SUBSTEPS`, `TUNE`, `SYSID`, `LIKELIHOOD`, `ENERGY_TOL` | "one command lists the settings of the form; the other values have five homes" |
| A41 · D:151 | `nmpc.py` imports RunLab | TRUE, with a gap | proto nmpc.py:16, 21; in steps 2.3 and 2.4 estimator.py and run.py import it too, and today neither does (estimator.py:3–6, run.py:3–7) | name the three files |
| A42 · D:153 | `form.py`, about 40 lines | TRUE | 42 lines | none |
| A43 · D:153–155 | the six functions "are in `bench.py` today" | FALSE for two | `part` is new and `count` is one `param.Integer` written in place (bench.py:130); D:178–179 has it right | "four of them" |
| A44 · D:157 | step 2.1 is the same in both designs | TRUE of the page's design B | the second designer does it last and as one file (its lines 613–617) | say so |
| A45 · D:166–168 | what moves in step 2.1 | TRUE | ocp.py:23, 303, 330, 358, 401, 418; control.py:96 | none |
| A46 · D:169 | no signature changes | TRUE for proto | `git show 215abd4:nmpc.py`, lines 21 and 301 | none |
| A47 · D:170–171 | "Nothing below line 300 of `ocp.py` uses `config.py` or `model.py`." | TRUE | the last uses are ocp.py:74–76 and 233–234; line 327 names config.py in a comment only | none |
| A48 · D:171–172 | the decision of 2026-12-26, in quotation marks | FALSE as a quotation | decisions.md:86–88 reads "the NMPC's OCP is written once, in `ocp.py`, with no solver in it"; step 2.1 deletes the file that it names | quote it whole; say that its file's name changes |
| A49 · D:173–174, P:68 | "Also edited" in step 2.1 | FALSE by omission | also docs/math.md:477–478, 587, 607; config.py:123, 151; estimator.py:41; README.md:104; and `uv sync` once `py-modules` changes (FACTS 22). No test catches a stale bare file name (status.md says so) | list them |
| A50 · D:178–179 | the five helpers and where they come from | TRUE | bench.py:41, 49, 53, 60, 130 | none |
| A51 · D:180–184 | the 27 names | TRUE as a set | the same 27 as bench.py's `nmpc_*`; the order is not the form's of today | give the order and the group of each |
| A52 · D:180 | "today's default, label, unit, bounds and description" | FALSE by omission | the conditions (bench.py:156, 158, 168, 171), "may be left empty" (bench.py:76, 136) and the group are not named | add them |
| A53 · D:188, D:190, D:194–195 | `nmpc.problem`, `nmpc.limits`, "(2, 2), NaN for none" | TRUE | proto nmpc.py:118, 112–116; the page does not say that the rows are the two angles and the columns the two sides | say it |
| A54 · D:189 | `nmpc.controller(..., reference, options, ...)` | FALSE against proto | proto nmpc.py:399 gives `reference` and `options` default values, and proto bench.py:193–196 passes no `options` | one of the two |
| A55 · D:199 | `--set nmpc.horizon=0.4` | TRUE | FACTS 2 | none |
| A56 · D:202–203, W:122–123 | "Refusals, each naming the setting": a setting of the part under another controller | FALSE | RunLab says "nmpc is set, but nmpc applies only when controller is one of ['NMPC']" (FACTS 2; runlab/record/config.py:266): it names the part, not the setting or its value; today's refusal names both | list it under what design A gives up |
| A57 · D:204 | an old name is refused | TRUE for `--set` and a settings file | not for a saved simulation (A36) | say which |
| A58 · D:205, D:144–145 | the new refusal names both settings | TRUE for proto | proto bench.py:191–192 | none |
| A59 · D:206 | "today's refusals inside the OCP, unchanged" | FALSE for proto | proto nmpc.py:173–174 is a refusal that main does not have | specify it (B3) |
| A60 · D:209 | `sysid.py` and `tune.py` not touched | TRUE | neither names the NMPC or `ocp` | none |
| A61 · D:215–217 | steps 2.3 to 2.5 | CANNOT BE CHECKED | not built (D:272); B8 and B11 give what the code says about them | — |
| A62 · D:219–220 | a part "cannot say" three settings to one controller and six to two | FALSE | two parts, each behind its own condition, say it; bench.py:66 holds both conditions today | "it waits for task 4, where control.py is split" |
| A63 · D:240–241 | the test of the maths page exists | TRUE | tests/test_nmpc.py:58; what it catches is in B2 | B2 |
| A64 · D:242–243, P:85–86, W:137 | twelve simulations; together all 80 settings off default | TRUE | `spikes/refs/main/simulation/`, 12 files of 80 settings each; every setting differs from its default in at least one | B4 |
| A65 · D:244, P:87 | `--refly` "compares every value" | FALSE | runlab/refly.py: equal to within 1e-9 relative and 1e-12 absolute; the key numbers are reported and do not fail it; the file's header (the charts) is not compared; a setting is compared only where both have its name | "compares every series of the record, to one part in 10⁹" |
| A66 · D:244–246 | check 2 "does not depend on Claude's code" | FALSE for design A | the copies are first rewritten by Claude's script (P:87–88, `proto/translate.py`) | check 4 is the one that does not |
| A67 · D:247, P:89 | the cache names a file by a hash of its C source | TRUE | ocp.py:303–324 | none |
| A68 · D:248, P:89–90 | the same files, so "the C source of every OCP is the same" (D); "the same OCPs" (P) | D: TRUE. P: FALSE | README.md:61–62: the values of the limits are not in the compiled code | P:90: "the same C source" |
| A69 · D:260 | 26 tests passed after each step | TRUE per RESULTS.md:8, 20 | not run again here | none |
| A70 · D:263 | 195 files | TRUE | 195 `.so` files in `/tmp/furuta_nmpc` now | none |
| A71 · D:264 | exit code 3 | TRUE | runlab/cli/__init__.py:132 | none |
| A72 · D:265–266 | the new test passed, and failed on a setting never read | TRUE per RESULTS.md:33 | not run again here | none |
| A73 · D:267 | 80 settings | TRUE | 53 on the form and 27 in the part | none |
| A74 · D:268, P:141 | 2145 lines and 2147 | TRUE | `wc -l` on main and on proto | none |
| A75 · D:268–269 | "`config.py` lost 62 lines and `bench.py` 99; the NMPC's file gained them" | FALSE in part | 161 lines left the two files; nmpc.py gained 99, form.py 42, solvers.py 12 | say so |
| A76 · D:283–284, P:163 | status.md holds the question open | TRUE, with a gap | status.md also records the developer's own "Against it": "In the absense of a design, the numbers are not that important" | add it |
| A77 · P:3, P:7–8 | RunLab 1.31.0; no code changed in either repository | TRUE | BenchLab pyproject.toml:10, commit `cdd07fe`, clean; the pendulum and project-notes hold only untracked documents | none |
| A78 · P:34, W:83 | the loop returns 8 values in a fixed order | TRUE | run.py:49 | none |
| A79 · P:35 | "`bench.py` compares the controller's name in 18 places" | FALSE | 9 lines today (bench.py:276, 278, 280, 333, 380, 397, 461, 467, 487); the developer's own page of task 1 says 9 and gives 18 as issue #39's count at an older commit (01-the-map.md:83–85) | 9 |
| A80 · P:36 | the fading of the disturbance is written twice | TRUE | estimator.py:49; ocp.py:100 | none |
| A81 · P:40–42 | the map: 27 arrows today, 29 in proto; each box's "used by" | TRUE | counted from the imports | none |
| A82 · P:44 | "The first seven rows ... are specified on its design page." | FALSE for two | the rows of `estimator.py` and `run.py` rest on steps 2.3 and 2.4, one table row each (D:215–216) | "the first five" |
| A83 · P:50 | what config.py keeps | FALSE by omission | `PID_GAINS`, `RK4_SUBSTEPS`, `ENCODER_RESOLUTION` and `FRICTION_ID` have several readers or are read inside config.py itself (config.py:105–110) | list them |
| A84 · P:57 | the PID's anti-windup rule | TRUE | control.py:26–41 | none |
| A85 · P:69–72 | the files touched in steps 2.2 to 2.4 | FALSE by omission | 2.2: README.md:51, 63, 101; docs/math.md:478. 2.3: tests/test_bench.py:15, 63; docs/math.md:294, 356, 364. 2.4: sysid.py:60, 136–137 and tune.py:74 call `run.simulate`; tests/test_bench.py:15, 73; model.py:62, 67, 85 take the plant as a dict | list them |
| A86 · P:72 against D:217 | the contents of step 2.5 | FALSE: the two differ | P adds run.py and viz.py; D names `TUNE`, `SYSID`, `LIKELIHOOD` and "the defaults of the experiment" | one list (B8) |
| A87 · P:85, P:88 | 1 to 4 s each; about one minute for the twelve | TRUE | the durations in the 12 files; FACTS 17 for the minute, not run again | none |
| A88 · P:92–93, W:127 | a field that only the old file has is not compared | TRUE | runlab/refly.py; FACTS 21 | none |
| A89 · P:102–103 | the fifth entry and the last entry | TRUE | control.py:132, 134 | none |
| A90 · P:109 | task 3's terms and tool | TRUE | tasks.md:24 | none |
| A91 · P:115–116, P:139 | the issues' questions; "its six questions" | CANNOT BE CHECKED | the issues are on GitHub; reading them there would check it | — |
| A92 · P:129 | a new solver today: ocp.py and config.py | TRUE | ocp.py:330–421; config.py:161–165 | none |
| A93 · P:130 | "four places of `bench.py`" | FALSE | six: the form (189–199), the mapping (291–293, 303–304), the fill (345–350), the fields (443–445), the charts (506–514), the numbers (548–549); the "after" cell leaves out the last four, which stay in bench.py | recount both cells |
| A94 · P:131 | 5 places | TRUE | control.py:138; bench.py:352, 353, 446–449, 516–520 | none |
| A95 · P:133 | 6 lines of the test file; 5 lines of the README | TRUE; CANNOT BE CHECKED | tests/test_bench.py:16, 17, 50, 57, 63, 73; the README names the PID on 9 lines and as a controller of its own on 2 (19, 104): which five is not said | name the five |
| A96 · P:134 | "one line of a list (tasks 3 and 4)" | FALSE | no direction of the plan makes a list of estimators; P:113–116 is a list of controllers | drop, or add the list |
| A97 · P:136 | no code for the study | TRUE | the form has the plant's 15 | none |
| A98 · P:149–150 | the study scripts replaced the project's values | TRUE | project-notes/furuta/studies, for example `c.NMPC["options"] = c.NMPC["options"] ...` | none |
| A99 · P:151–152 | the NMPC uses the estimated length whenever there is one | TRUE | bench.py:293 | none |
| A100 · P:153 | three lines | TRUE | control.py:44–46 | none |
| A101 · P:159 | design B is "every settings class in `config.py`" | FALSE since D was rewritten | D:75–78: design B is the flat form; the classes in config.py are the first dropped design (D:105–106) | rewrite the row |
| A102 · P:175–177 | five settings never changed and never mentioned | TRUE | one value in all 62 files; FINDINGS.md names none; config.py:23–26 for the two frictions at 0 | none |
| A103 · P:178–180 | 16 more | CANNOT BE CHECKED | eight of the 16 are named; by my count 55 of the 80 settings hold one value in all 62 files (13 of the NMPC, 10 of the EKF, 32 others); the list of the 16 would check it | the list |
| A104 · P:181 | 57 and 61 of the 62; none with the PID alone or in open loop | TRUE | counted over the files | none |
| A105 · P:182–184 | the PID alone and the hybrid give the same states and inputs | TRUE per FACTS 24, conditions cut | the comparison also had a disturbance of 20 mN m and a step of the arm's reference; FACTS 24 adds that the two differ once a disturbance pushes the pendulum past the angle at which the PID gives the input back | give the conditions and the exception |
| A106 · P:194 | "Every project writes the same few functions that declare a setting." | FALSE | the two other RunLab projects on this computer write `param.Number(` directly; only the pendulum has such helpers | "the pendulum writes" |
| A107 · P:198 | RunLab's README: "another piece's Config" | TRUE | BenchLab README.md:250 | none |
| A108 · W:19–20 | Parnas 1972 | TRUE from memory | Communications of the ACM 15(12), pages 1053–1058; the sentence is a paraphrase | none |
| A109 · W:32 | 27 pull requests changed a Python file of the root; 24 of them config.py | TRUE | recount | none |
| A110 · W:33 | the three files changed together in nine | FALSE | ten: #17, #19, #21, #27, #28, #29, #30, #31, #38, #44 | ten |
| A111 · W:34–35 | "Planned, from `status.md`" | FALSE | status.md heads that list "Ideas, in no order. Options for when an increment is picked, not a plan."; only the two controllers are in the developer's list of four | "ideas of status.md" |
| A112 · W:38 | three files that "always" change together | FALSE | 10 of 27; 10 of the 14 since #17 | "often" |
| A113 · W:40 | "in five minutes" | CANNOT BE CHECKED | 36 merges, one `git diff` each, and each diff read to tell what kind of change it was; the author's own counts are wrong three times (A6, A110, A116); timing the developer would check it | a script, with its output |
| A114 · W:60 | the grep | TRUE | 30 hits in 5 files; tune.py's is another horizon | say so |
| A115 · W:65–66 | "Today four places each know a piece of it." | TRUE | the drawing's four orange boxes | none |
| A116 · W:68–69 | "changed in the same pull request seven times" | FALSE | a declaration of the prediction horizon and a line that names it changed together in #12, #17 and #19: three times | three; or say it of "an NMPC setting", eight times (A34) |
| A117 · W:70–71 | cohesion; Stevens, Myers, Constantine 1974 | CANNOT BE CHECKED | the reference is right from memory (IBM Systems Journal 13(2)); as I remember, the paper's own words are "binding" and "cohesiveness"; the paper would check it | cite task 1's page for the term |
| A118 · W:71–73 | Hunt and Thomas, the quotation | TRUE from memory | "The Pragmatic Programmer", 1999, the DRY principle | none |
| A119 · W:75–76 | 5 ms and 1 ms | TRUE | config.py:166, 29 | none |
| A120 · W:86–88 | Fowler, from Don Roberts | TRUE from memory | "Refactoring", 1999, chapter 2; the book's word is "refactor" | none |
| A121 · W:117–118 | three scripts of 40 to 100 lines | TRUE | 40, 66 and 102 lines; they exist only in the session's scratch folder | say where they are kept |
| A122 · W:129–130 | "Two of those four would have been found after the build" | CANNOT BE CHECKED | it is about what did not happen | drop |
| A123 · W:140 | flown again on unchanged code, every value the same | TRUE per FACTS 17 | not run again | none |
| A124 · W:145–146 | Feathers 2004 | TRUE from memory | "Working Effectively with Legacy Code", chapter 13 | none |
| A125 · W:148–149 | the command; a file that matches is written again | TRUE | runlab/cli/__init__.py:69, 119–143; runlab/refly.py | none |
| A126 · W:157–158 | "Two losses showed up that no reading had shown" | FALSE by the walkthrough itself | W:126 gives the condition as a finding of step 6; FACTS 1 records the heading "<part label> · <inner group>" from the first script | "both were known from step 6" |
| A127 · W:161–162 | Kent Beck | TRUE from memory | a short public message of 2012; no place is given | name the place |
| A128 · W:129–130 | Extreme Programming's "spike" | TRUE from memory | no source is given | add one |
| A129 · W:171–172 | 'the section "Corrected after a review"' | FALSE | the walkthrough has no such section; its headings are at lines 11, 22, 165, 177, 184, 198, 213 | write it, or cut the sentence |
| A130 · W:173–174 | 32 agents, 24 and 8; four of 24 reports checked | CANNOT BE CHECKED | the session's record holds 39 agents' transcripts in two workflows; a count by workflow would check it | — |
| A131 · W:175 | "checked each fact that the three documents cite" | FALSE | every row marked FALSE in this table | cut |
| A132 · W:192 | "the same four changes" | FALSE | D:91–101 has nine rows | name the rows |
| A133 · W:215–219 | answer 1 | FALSE in its count | "third of nine arguments" and "its own list" hold (bench.py:301; sysid.py:113); by the exercise's own test, a rename, the name `ekf_q_arm` is typed in two places (bench.py:183, 301) | C7 |
| A134 · W:221–225 | answer 3 | TRUE, incomplete | the eight lines are right; estimator.py:45, 48 and 80, which make the order, are missing | add them |
| A135 · D's drawing | four orange boxes today, one in design A, one in design B | TRUE | read from the file's cells; agrees with D:93 | none |

## B. The design

1. **The page misstates what the developer decided (D:45–61).**
   Evidence, from the developer's answers of 2026-12-28. At 18:26 the developer ticked four goals, each offered "with the check that would prove it"; for the fourth the text was "keeps its fields, labels, groups, units and defaults. Check: the list of fields before and after, compared". At 18:22 the developer picked "The 18 places stay" as a non-goal. At 18:28 and 18:30 the developer wrote "i am not sure if any of these should be a non-goal or not" and three times "not sure", about four other candidates: the EKF's settings, renaming settings, degrees said once, the PID's and the plant's settings. At 18:48 the developer ticked all four permissions: the names in the form; config.py's rule; "Unused settings ... may be deleted with their code in ocp.py. I first list every setting with what uses it, and you say which go"; and "The numbers: A closed-loop simulation at the default settings need not give the same numbers after the change as before".
   Against this the page says that the developer answered "not sure" to each of its five non-goals: one was the developer's own pick and the other four were never asked. It reports two of the four permissions (D:51–52). It keeps "No number moves" as a goal with no word that the developer released it. It proposes "none is removed" against a permission given. It takes three of the four "not sure" candidates into the task (the EKF's settings in step 2.3, the renaming in steps 2.2 to 2.4, the plant's settings in step 2.4) without saying that it settled them.
   Change: rewrite D:45–61 from the five answers with their times. Mark each non-goal as "the developer's pick", "never asked" or "the developer was not sure". Say that goal 3 is kept by Claude's choice, and why. Deliver the promised list (finding 7).

2. **The check that the developer ticked for goal 4 is not among the six, and a build with a wrong default passes all six (D:236–254).**
   The wrong build: in `nmpc.Settings` one default is mistyped (`r_change = number(160.0, ...)` for 1600.0), or a label, a unit, an end of an allowed interval, a description or an inner condition is lost. Check 1 passes: in proto the test of the maths page takes both sides from `s`, and tests/test_bench.py leaves the NMPC out (its line 4). Check 2 passes: each of the twelve saved files holds all 80 values, the NMPC's 27 among them, so a re-flight never takes a default. Check 3 passes: the same values give the same C source. Check 4 is a count. Check 5 passes: the setting is read. The first simulation made from the form after the merge then moves a number in silence, against goals 2, 3 and 4.
   The risk is real: the 27 defaults are literals typed again in proto (`q_pendulum = number(131.312, ...)`). I compared proto's 27 declarations with main's by script: they agree but for the one condition. No check of the page would have said so.
   Change: add the developer's own check. `fields_of(bench.Config)` (runlab/record/config.py:330–342) gives each setting's name, default, label, unit, group, description, interval, choices, condition and "folded". Write it to a file on main and after the step, map the new names back, compare; the only differences allowed are the names, the headings and the one condition. The text of `furuta settings simulation` (D:232) is weaker, since it prints no condition (runlab/cli/__init__.py:109–116). Design A needs this check as much as design B; the page offers it only for B.

3. **The one condition between two blocks becomes a hand-written refusal that no check exercises, and built wrongly it fails in silence (D:142–145, D:205).**
   Evidence. Today two things hold the condition: the form (bench.py:181) and the mapping (bench.py:291). In design A both go and one `if` in bench.py replaces them. None of the six checks runs it: proto has no test of it (the only `pytest.raises` in its tests is for the disturbance between two sampling instants), and no comparison simulation has `nmpc.disturbance` on without an estimated disturbance. If the `if` is missing or wrong and the time constant is passed as main passes it (bench.py:293, always), then with `nmpc.disturbance` on, `ekf_push` off and `ekf_length` on, the fifth entry of what the EKF returns is the factor on the pendulum's length, about 1, and control.py:132 hands it to the OCP as a disturbance of about 1 N m, twenty times `MAX_TORQUE`, with no error. Proto guards this twice more (nmpc.py:173–174, and bench.py:196 passes no time constant unless a disturbance is estimated); the specification lists neither and says "unchanged" (D:206, A59).
   Change: specify both refusals and the rule for the time constant. Add one test that expects the refusal, shown failing with the `if` removed. List under "gives up" that the refusal comes when the simulation is built, not on the form.

4. **"Off its default" does not mean that a wrong wiring changes a value (D:242–248, P:85–90, W:137–139).**
   Evidence, read from the twelve saved files.
   - `ekf_length_hold` is off its default in `pid-ekf-plant` alone (15° for 20°). There the pendulum stays within 10.0° of the unstable equilibrium, so the estimator never corrects the factor on the length for either value (estimator.py:80): the factor is 1 and its standard deviation 0.25 at every instant. A default used in place of the form's value passes. This setting belongs to step 2.3, the step proposed for the developer's hand.
   - `swing_leave` is off its default in `swing` alone (50° for 45°). After the PID takes over, the pendulum stays within 24.9° of the unstable equilibrium: the value never acts.
   - The upper constraint on the pendulum's angle is set in two simulations, at 250° and at 200°; the angle never exceeds 40.3° in either. In `nmpc-limits-hard` no constraint on an angle is active: the arm's angle stays between −36.8° and 88.5° against −150° and 170°.
   - The number `limit_passed` is 0.0 in all three simulations with constraints on the angles, the key numbers do not fail a re-flight, and the charts' lines are in the file's header, which is not compared (A65). Step 2.2 changes exactly those lines of the bench (proto bench.py:236, 370, 387). A chart whose limit lines are drawn in radians on an axis in degrees passes all six checks; D:271 says the charts were not opened, and no check is proposed for them.
   - Check 3 cannot see the value of any constraint (README.md:61–62).
   - 63 of the 80 settings are off default in exactly one simulation; `pid-ekf-plant` alone carries 29.
   Not known by reading: whether a constraint that is not active moves a value by more than one part in 10⁹ through IPOPT's barrier.
   Change: D:242–243 and W:137–139 claim "set off its default" and no more. To claim that a wiring error is seen, show it per setting: for each of the 80, a pair of simulations on main that differ in that setting alone and differ in a series; or, in the built code, the setting replaced by its default, a re-flight, and exit code 3 required. List the settings for which the twelve have no such pair. Compare the key numbers and the charts' declarations in the steps that touch them.

5. **The counts from the history that carry the argument are wrong (D:31–34, D:130–131, W:30–33, W:68–69, P:35).**
   Evidence: A6, A34, A110, A112, A116, A79. They carry "What a change costs", the third reason of the choice, steps 1 and 3 of the walkthrough, and the plan's second kind of repeat. With the right counts the argument holds and is stronger: eight pull requests added NMPC settings to the form, and all eight changed config.py, bench.py and control.py together.
   Change: restate with eight and without #32, with three for the prediction horizon, ten for the three files, nine lines for the controller's name; give the script that reproduces each count.

6. **The choice of design A goes against the rule that the page itself quotes, and three of its five reasons do not separate the designs (D:113–157).**
   - The planned controllers (D:123–125): both designs edit the controller's file and bench.py (A23). The difference is where the declarations sit, and the form of a controller's file is task 4's question, which the developer draws (tasks.md:29).
   - bench.py changes most often (D:126–129): it keeps changing in half of the cases (A33).
   - A setting and its use change together (D:130–131): rests on a wrong count (A34). Counted in files, a new NMPC setting is one file in A and two in B. This is A's real advantage, and the table hides it by counting places only.
   - Usable without the bench (D:132–133): holds for the defaults (A27). Its evidence is not on the page: 40 of the 83 study scripts in project-notes' `furuta/studies` build the OCP or the NMPC without the form.
   - The developer's own idea (D:134–135): step 2.1 meets it in both designs (D:157).
   The comparison is one-sided: A was built and measured (D:256–269), B "was not built" (D:234), its column is written with the same confidence (A22), and B's steps 2.3 to 2.5 are not outlined at all.
   B's origin is misdescribed (A20). What the second designer proposed and the page does not carry: the open-loop input and the PID alone deleted first, the second being the developer's own idea (status.md); the settings in three slices of 6, 11 and 10, one pull request each; the NMPC in one file, last; about 60 lines fewer; and B's own costs: `sysid.py` and the OCP's tests import the bench, a group is found by a text typed 22 times, bench.py stays the largest file (its lines 486–508, 569–617, 644–649, 672–717).
   Losses of A that "gives up" does not list: the refusal that names the part and not the setting (A56); degrees inside the blocks (finding 13); the 40 study scripts, and the conditions of the 18 simulations that wait, written with the old names (FINDINGS.md:1245); values off the form in five homes with no command that lists them (A40); the name `nmpc` for both the module and the part inside `class Config` (RESULTS.md:36).
   Change: say that the page's criterion gives a tie, that the developer's rule gives B, and that A is chosen for one file per change and for use without the bench, with the study scripts as evidence. Build B's step 2.2 on the copy before asking, or head its column "estimated". Put the second designer's whole proposal, with its own section 13 against itself, before the developer.

7. **After "A better design might mean to remove old code", the work removes nothing, and it moves every setting before asking which may go (D:56, D:268, P:167, P:171–186).**
   Evidence: 2145 lines become 2147; the first non-goal is "none is removed"; P:167 proposes "none in task 2". The developer allowed the removal of unused NMPC settings and was promised the list of each setting with what uses it (finding 1). 55 of the 80 settings hold one value in all 62 saved files, 13 of them the NMPC's; the plan accounts for 21 and names none of the NMPC's 13 (A103). The order makes the most work: in step 2.2 a setting is declared anew, renamed, rewritten in 62 files and covered by the checks, and may be deleted "in one line" after (D:56, P:186).
   Change: before step 2.2, deliver the list: per setting, how many saved files and how many study scripts change it, and the lines of code that go with it. The developer strikes settings first; each one struck is one less to move, rewrite and check. Say in the first lines of D and P that the redesign as proposed removes no feature, and why.

8. **Steps 2.4 and 2.5 gain no place by the page's own criterion (D:216–217, P:71–72).**
   Step 2.4. The plant's 15 go by a rule today (A13): a name is typed twice, in config.py and on the form. After the step "the defaults stay `config.py`'s values": twice again. The plan's cost table has no row that the step makes cheaper (P:136, "no code" before and after). The step costs a third renaming on the form; a third rewrite of the saved files, by another script, since the 15 names have no common beginning (`motor`, `m_arm`, ..., `pend_w_breakaway`) and `proto/translate.py` moves by one; RunLab imported by run.py; a new signature for `run.simulate` with four callers (bench.py:313, sysid.py:60 and 136, tune.py:74); and model.py's functions, which take the plant as a dict (model.py:62, 67, 85). Issue #41 is about the NMPC's and the EKF's settings (status.md), and the developer was "not sure" that the plant's belong to the task.
   Step 2.5. A value with one reader is typed once today and once after. Its home then depends on how many files read it, so it moves back when a second reader comes; `SWING_UP` would move to bench.py in step 2.5 and again in task 4. `TUNE`, `SYSID`, `LIKELIHOOD`, `solvers.OPTIONS` and `ENERGY_TOL` then live in five files, and a new value for the tuner is an edit of tune.py, against the purpose that D:148–149 says is kept. The rule that changes is the developer's global one, for every project. D and P list different contents (A86), and neither names `ENERGY_TOL`, `UPRIGHT`, `BALANCED_FROM`, `SYSID_RUN`, `RESULTS_DIR`, `SCENE_FPS` or `TRAIL_S`, each read by one file.
   Change: drop both from task 2, or give for each the change that becomes cheaper, counted.

9. **The saved simulations and the recipe of the proof have no home that git keeps (D:139–141, D:207–208, P:85–88, P:163).**
   Evidence. `.gitignore:4` ignores `results/`: the 62 files are on one computer, and "a script that is used once" has no home and no check (D:271–272 says the 62 were not rewritten). 15 of the 62 lack `nmpc_terminal_weight`; 12 of those are NMPC simulations made before the terminal cost existed (commits `a7f5ee7`, `b745e4b`, `5a443ac`, `98f09b3`) and are read today with the weight at its default 1.0. A rewrite "in place" keeps that error unless it writes 0.0, and status.md says the developer compares with those simulations. The recipe of check 2 (`spikes/reference_runs.json`, `make_reference.py`, `coverage.py`, `proto/translate.py`, `proto/refly.sh`) exists only under `/tmp/claude-1000/s/866681969438/scratchpad/redesign/`, which a restart clears. None of the three documents lists the settings of the twelve. P:163 proposes "made anew on main before each step" and does not say from what. So the developer cannot repeat the central proof from the documents: against the pendulum's rule "Every number comes with its conditions" and against how-we-work.md:103–105.
   Change: name the home of the recipe and of the rewriting script. Give the twelve as a table: name, controller, the settings off default. Add a check of the rewrite: per file the count of names moved, and one file re-flown. Decide what the 12 files without the terminal weight get.

10. **Step 2.2 changes two things at once, and one rule is false for three steps (D:176–209, D:217).**
    Evidence. In one pull request: a new file; 27 declarations typed again; the form's 27 fields replaced by a part; every NMPC name on the form renamed; five headings and a new order; a condition turned into a refusal; a new signature for three functions; the solvers' options moved; about 45 lines of the OCP's test rewritten (RESULTS.md:35), so the test that guards the OCP changes with the OCP; the copies rewritten; 62 files rewritten. The walkthrough's own rule is "change one variable at a time, so that a difference has one possible cause" (W:162–163), and the developer asked for "incremental steps" (tasks.md:13).
    A split that keeps each proof clean. First, `problem`, `controller` and the helpers take one object in place of 27 arguments, built by today's mapping: no name on the form changes, and the twelve are re-flown as they are, with no script of Claude's between. Then the declarations move and the form holds the part: only names change, and the proof is the comparison of the two lists of fields (finding 2) and the re-flight after the rewrite.
    The rule: the row "Every parameter and setting, with its source: `config.py`" of the pendulum's CLAUDE.md, and README.md:51, become false at step 2.2; D:217 changes them at step 2.5. CLAUDE.md says that changing that table is a decision, entered in decisions.md.
    Change: split step 2.2; enter the decision with the first step that takes a value out of config.py.

11. **The piece "by hand" is not small and is not "step 2.2 over again" (D:215, D:280, P:70, P:162).**
    Evidence. how-we-work.md:100–101 says "one small piece"; the pieces so far were `rod`, `rk4` and `integrate_sample`, one function and one test each (tasks.md:39–44). Step 2.3 is a whole pull request: 12 declarations with RunLab's helpers; estimator.py's body rewritten from lists and dicts to names (estimator.py:9, 45–51, 80); two imports that estimator.py does not have; a setting in degrees inside the estimator (`ekf_length_hold`, converted today at bench.py:304); a second caller that builds from `c.EKF` and `c.LIKELIHOOD` (sysid.py:113), which the step removes or moves; the bench's lines that read `cfg.ekf_*`; the refusal of step 2.2 rewritten; two lines of tests and three of docs/math.md; a rewrite of the saved files. The NMPC's settings were scalars passed by name; the EKF's are packed (A12). Its proof is the weakest of the steps (finding 4, first item). The second designer proposed for the hand "the three lines that build `Q_c`, `R` and `P0_std` from `s`" (its line 595).
    Change: propose one function with its test: those three lines, or the comparison of the two lists of fields of finding 2, which would also be a check that does not depend on Claude's code.

12. **The specification of steps 2.1 and 2.2 leaves twelve things open (D:164–209).**
    1. The group and the position of each of the 27 on the form (A39, A51).
    2. The conditions, "may be left empty" and "folded" of each (A52).
    3. Whether `reference` and `options` have defaults, and what `options` holds (A54).
    4. The time constant of the disturbance: none unless a disturbance is estimated, or always the EKF's value (finding 3).
    5. The second refusal (A59).
    6. `nmpc.limits`: which axis is the angle and which the side (A53); who else may read `s.theta_min` (finding 13).
    7. Where the reasons go: 37 lines of comment (config.py:123–159) are to become 27 comments, and their sources "[n]" are explained in config.py:1–4 only.
    8. The edits outside the code, and `uv sync` (A49, A85).
    9. The tests that change, by name: P:69 says "both test files", D says nothing.
    10. The script for the saved files: its home, its rule for a file that lacks a name, its check (finding 9).
    11. The name `nmpc` for the module and for the part inside `class Config` (RESULTS.md:36).
    12. What the bench's record, numbers and charts read after the step.
    Change: write each into the specification; how-we-work.md:100 puts Claude's questions before the code, and these are twelve of them.

13. **Design A puts degrees inside the blocks, against the pendulum's rule, and the page lists it nowhere (D:196–197).**
    Evidence. "A setting has the unit of its declaration. The four constraints on the angles are declared in degrees": `s.theta_min` is in degrees inside nmpc.py, and in step 2.3 the EKF's angle inside estimator.py. The pendulum's CLAUDE.md: "SI units and radians in the code; degrees in figures". Today the bench converts (bench.py:269–271, 304), and design B hands radians (D:77–78). A line of nmpc.py that reads `s.theta_min` in place of `limits(s)` gets degrees, and check 5 counts it as read.
    Change: list it as a loss of A and a gain of B; or try whether a part can hold SI values while the form shows degrees.

14. **The plan designs tasks 3, 4 and 5, which are the developer's (P:57–58, P:75, P:102–120, P:130–135, W:195–196).**
    Evidence. tasks.md:29: "from task 4 you draw them and Claude critiques". The plan names the files `swing_up.py` and `signals.py` and what each knows; "one file per controller; one list of controllers; the PID alone goes as a choice"; what a controller's file holds; "one family: step, pulse, sine"; and costs "after" counted on those designs. W:195–196 sends the developer to "the plan's direction of task 4". For task 3, where the developer chooses between two designs, P:108–111 answers both of the issue's questions (five field names; `model.py`). "A direction and not a design" (P:45–46) does not undo a table with file names and counted costs. Choosing A in task 2 also fixes a part of task 4: a controller's file holds its settings class.
    Change: for tasks 3 to 5 keep the problem, the changes to count and the issue's questions; cut the file names, the lists, the field names and the "after" cells. Say on D that design A decides where a controller's settings live in task 4.

15. **A design between A and B was not compared (D:103–111).**
    The block's file declares its settings in a class under today's names (`nmpc_horizon = number(0.5, "NMPC", ...)` in nmpc.py), and `bench.Config` inherits the blocks' classes. The declaration is then in the block's file, as in A; the form stays one flat class, so the names, the 62 files, the one heading and the condition between the NMPC and the EKF stay, as in B. Not known: whether RunLab's `Settings` accepts a form put together by inheritance; where "the controller is the NMPC" is then written; whether the block's class alone passes its own conditions (FACTS 4 suggests not). A script of about 20 lines answers it. The page compares five designs and not this one.
    Change: try it, and compare it or say why it fails.

16. **The three documents disagree, and they put 18 decisions to the developer (D:274–284, P:155–169).**
    Evidence: A101, A86, A132, A129. D lists 7 decisions and P lists 11; seven are the same in other words. how-we-work.md:45–49 asks for at most four at a time, only what is "theirs and blocking", with a default said in one line. The three documents are 719 lines for a reader whose rule is "The answer first, a phone's screen long" (how-we-work.md:31).
    Change: one list in one place. First the three that block: A or B; what is deleted; the saved simulations. The rest with Claude's default in one line each.

17. **Smaller.**
    - Check 4 (D:249–250) cannot be carried out as written (how-we-work.md:103–105): it names no setting to add, no command, and not what should then appear. A setting that is declared and not used also makes check 5 fail, which the text should say.
    - `form.py`: P:194 proposes that RunLab take these helpers, so the file is made to be removed; the two other projects declare with `param.Number` directly (A106). That way was not compared.
    - Task 2's tools are "data classes, Pydantic" (tasks.md:17–18). D drops data classes in one bullet (D:110–111) and never names Pydantic; the second designer listed both as left out and "the developer's call" (its line 670). The decision is missing from D:274–284.
    - Check 2's claim not to depend on Claude's code holds for design B, where nothing is rewritten, and not for A (A66): an advantage of B that the page does not list.

## C. The teaching document

1. **Three of the eight steps carry a "You can do it" (W:40, W:60, W:148); steps 3, 4, 5, 6 and 8 do not.** Steps 3 and 5 are the two that are design, and both are told. Step 3 states the answer ("what this setting is") and a slogan, and does not show how a decision is found. The drawing holds the method: the line "knows:" in each box, whose union over the orange boxes is the decision. The step should say so and let the developer do it for one EKF setting.

2. **Step 5 hands away the step that makes designs (W:92–109).** Design A appears with no account of where it came from, and the second design came from asking an agent. "The surest way to get such a design is to ask someone who has not seen the first" rests on one case, in which the one asked had been told the first design's core (A20). The developer wrote "I DONT KNOW HOW TO DESIGN SOFTWARE" and asked to "do a bit more myself". A rule that can be applied alone is in the material: for the decision of step 3, list every file that could be its home (config.py, the form, the block, a new file) and write one design per home. That gives design A, design B, the first dropped design and the data classes.

3. **Step 1's instruction cannot be carried out as written, and its own result is wrong (W:26–45).** Two commands and "five minutes" for 36 merges (A113); nothing says how to tell from file names that a pull request "added or changed NMPC settings"; "No other kind of change ... came as often" has no table (A7); of its four results three are wrong (A6, A110, A111), and the "always" of its reason is false (A112).

4. **Step 7 teaches the necessary half as if it were enough (W:137–139).** "In your terms it is not excited, so the error is not observable" is right for a setting at its default. The text then lets "off its default" stand for "observable", which finding B4 shows false in three settings. In the developer's terms: an input that is switched on excites nothing if the output does not respond, and what is observable is shown by a difference in the output.

5. **Claims that serve the author or have no support.** W:31 (A7); W:38 "always" (A112); W:68–69 (A116); W:88 "The settings are at four", where the plant's 15 and six of the hybrid's nine do not have the shape (A13); W:120 "none of it was in my head beforehand"; W:129–130 (A122); W:157–158 (A126); W:168–169 "Nearly every line of the design came from these five"; W:175 (A131).

6. **"Again, two agents" (W:170–172) goes against the developer's rule and words.** how-we-work.md:59–60: "Ask before any multi-agent fan-out, every time; lean on usage, no parallel reviewers unless asked". The developer the same day: "Maybe we should be a bit more conservative". It is also nothing that the developer does "myself". The sentence after it points to a section that does not exist (A129).

7. **Exercise 1 can be done, and its answer contradicts its question (W:188–190, W:215–219).** The question's test is a rename, which gives two places (bench.py:183, 301). The answer counts where the value passes, which gives four. The difference is the lesson: the EKF's settings travel by position, so the name is typed less often and protects less. The answer should say that. `grep q_arm` also hits the NMPC's `nmpc_q_arm`, which the exercise should warn of.

8. **Exercise 2 cannot be checked by the developer (W:191–192).** "The same four changes" does not exist (A132); design B for the EKF is outlined nowhere (finding B6); no answer is given.

9. **Exercise 3 can be done, and its answer is incomplete (W:193–194, W:221–225).** It leaves out the three lines of estimator.py that make the order (A134), and four of its eight lines answer another question, the first four entries.

10. **Exercise 4 cannot be done in twenty minutes as written (W:195–196).** Nothing says what an imitation-learning controller is in this code. "The places it touches today" needs the nine lines that compare the controller's name and five more kinds of place (A23). "The plan's direction of task 4" is not a design (P:45–46), and the exercise leads the developer into it (finding B14).

11. **The developer's terms are passed over and five new ones come in.** "Cohesion" is introduced as new (W:70), and it is task 1's (01-the-map.md:115). "Coupling", task 1's word for exactly what W:33 and W:37–38 count, is not used. Of task 2's three terms, "single source of truth" comes once (W:73) and "configuration" and "validation" never. Five named ideas are added: Parnas's criterion, the rule of three, the spike, the characterization test, Beck's line; the spike has no source (A128). how-we-work.md:106–107: "A term is tied to what the developer said or did, and then used by that name".

12. **The part that the developer can use alone is the checklist (W:198–211).** Its item 9 needs the correction of point 4. One item is missing, and its absence is this review's first finding: write down what the developer said, word for word, before the goals.

## D. Words

| Document and line | The words | The rule | A replacement |
|---|---|---|---|
| D:146–147 | "NMPC · Cost", a new heading that proto chose; no label of today's form | terms.md:148, objective function: Not "cost" alone | "NMPC · Objective function" |
| D:146 | "NMPC · Horizon", over the NMPC's sampling time, its integration steps and both horizons | terms.md:207: Not "horizon" alone | "NMPC · Sampling time and horizons" |
| D:15–16 against D's drawing, legend | "Part" is RunLab's way; "the part types the setting's name" is a box | one word with two meanings on one page; docs/design/README.md:13–14 uses "parts" for the boxes of a design; how-we-work.md:106–107 | keep "part" for a box; write "RunLab part" for RunLab's |
| D's drawing, designs A and B; P:182 | "bench.py, the hand-over"; "the hand-over angle" | terms.md:326, Open: "hand-over" is the maths page's word for the switch between two control laws, to be defined where first used; here it has two meanings and no definition | the drawing: "bench.py, where the NMPC is built". P:182: "the angle within which the PID takes the input over from the swing-up (20°, `swing_enter`)" |
| D:231, D:242, D:261, D:283; P:85, P:163, P:200; W:134 | "reference simulations" | terms.md:102: reference is "the value, varying in time, that a controlled quantity is to follow"; used so at D:61, D:194, P:58, P:118, P:135 | "comparison simulations" |
| D:231 | "are flown again as they are" | RunLab's word, used 12 lines before D:243–244 explains it | explain it at D:231 |
| W:127, W:140–141 | "RunLab's re-flight"; "Flown again"; "two flights" | used before W:148 gives the command; how-we-work.md:29–30 | at W:127: "the re-flight: RunLab repeats a saved simulation from its own settings and compares" |
| D:71, D:180, D:291; W:65, W:122 | "its bounds", of a setting | terms.md:153: a bound is "an inequality constraint on one single decision variable" | "its allowed interval" |
| D:154, D:178 | "a count", and the new function `count` | terms.md:257: a count is "the smallest change of angle that an encoder tells apart" | "a whole number"; name the function `whole` |
| P:50 | "the bound on the input" | terms.md:109, saturation; terms.md:153 | "the interval that the saturation allows for the input (`MAX_TORQUE`)" |
| P:50 | "the sampling time" | terms.md:315, Open: said with its owner | "the sampling time of the loop", as D:194 |
| P:50 | "the nominal plant" | "nominal" is not in the catalogue; terms.md:61, 69 | "the model parameters (`PLANT`)" |
| P:52 | "one RK4 step" | terms.md:35–36, a noun on a noun only where listed; terms.md:137 | "one integration step of RK4" |
| P:93 | "with the same tolerances" | terms.md:195: Not "tolerance" alone; and no document states one | "to one part in 10⁹, as `--refly` compares" |
| P:103–104 | "the estimate is one object with names. It holds the state's estimate x̂" | terms.md:90: the estimate is x̂; terms.md:261, augmented state | "what the estimator returns is one object with names: the estimate x̂, its covariance, and the other entries of the augmented state" |
| P:103, P:151–152 | "the length factor"; "the learnt length" | two names for one quantity, neither defined; terms.md:69 | once: "the factor on the pendulum's length, a model parameter that the EKF estimates"; then one name |
| P:138, P:147 | "a policy"; "to step the plant" | terms.md:85, control law; not defined | "a control law, which reinforcement learning calls a policy"; "to advance the simulated plant by one sampling time" |
| P:183 | "with the true state ... with the EKF" | terms.md:92–93 | "under state feedback ... under output feedback" |
| P:182–184; P:181; D:268–269; W:173–174 | "170° ... 165° ... 150° ... 120°"; "57 of the 62 ... 61"; "2145 ... 2147 ... 62 ... 99"; "32 ... 24 ... 8 ... Four of the 24" | how-we-work.md:36–37: "Numbers are not lined up in prose" | a small table, or the verdict in words |
| W:82 | "the swing-up law's 9" | the pendulum's CLAUDE.md: a hybrid is named as one | "the 9 settings of the energy swing-up + PID", as D:41 |
| W:19 | "a file hides one decision" | task 1's term is "module" (01-the-map.md:112, 45) | "a module" |
| W:70 | "The name of the property is cohesion" | the term is the developer's since task 1 (01-the-map.md:115) | "This is task 1's cohesion" |
| W:33, W:37–38; D:126–131 | files that change together, counted and not named | task 1's term "coupling" (01-the-map.md:113–114); how-we-work.md:106–107 | name it |
| D:286–292 | Configuration, Single source of truth, Validation | how-we-work.md:106–107: tied to what the developer said or did, then used by that name. Here they are defined in the last lines, tied to "On this page", and used nowhere in the body | tie "single source of truth" to the developer's count of four places and "validation" to the answer "It runs with config's value"; use both in the Context and the Choice |
| D:28; D:185; D:247; D:167; D:152; D:110; D:264 | "the signature"; "The interfaces"; "a hash of its C source"; "the cache"; "plain attributes"; "data classes"; "exit code 3" | how-we-work.md:29–30: a term once, defined, with its source; "interface" is task 3's term (tasks.md:24) | "the list of arguments of `problem`"; "a name computed from the text of the generated C program"; "the folder that keeps what was compiled"; define the rest at first use |
| W:138; W:140 | "a wiring error"; "the noise floor" | not defined | "a value that reaches the wrong place"; "how much two repeats of one simulation differ" |
| W:188 | "the process noise of the arm, `ekf_q_arm`" | terms.md:252: spectral density Q_c of the process noise | "the arm's entry of the spectral density Q_c of the process noise" |
| D:41, D:216; P:56, P:71, P:136; W:82 | "the 15 of the simulated plant", "the plant's settings" | terms.md:100: a setting is a parameter of a controller, of an estimator or of an algorithm; terms.md:69: a mass or a length is a model parameter | "the 15 model parameters of the simulated plant on the form" |
| P:173; W:182 | "one reader", "a second reader" | not said who: an agent | "one agent read them; no second one checked" |
| D:106; D:219–220; D:250; P:30; P:145; W:88; W:100; W:129 | "It has the costs of both."; "Their part cannot say today that three of its settings apply to one controller and six to two."; "The goal says one."; "Every step below removes one of them."; "Each with the event that calls for it."; "The settings are at four."; "From there, the mapping is not tidied: it does not exist."; "Two of those four would have been found after the build" | each cannot be read without the sentence before it | give each its subject: "This design has the costs of A and of B."; "One part for these nine settings cannot say that three apply to one controller and six to two controllers." |

## What was checked and holds

- The four places of the prediction horizon and their line numbers; the 27 names as a set; the counts 27, 12, 9, 15, 80 and 62; 2145 and 2147 lines; 14, 12, 11 and 11 pull requests since #17; 24 of 27; the map's 27 and 29 arrows; "nothing below line 300 of ocp.py".
- Every quotation of the developer in the three documents is the developer's.
- What the prototype is said to hold: the interfaces of `problem` and `limits`, `form.py`'s 42 lines, the refusal in bench.py, the 195 compiled files, exit code 3, the five headings. Its tests were not run again.
- RunLab 1.31.0 as described: a part, its heading, the two directions in which a condition cannot cross a part, a saved file with old names, the field that only the old file has.
- Within each comparison simulation like settings hold unlike values, so a swap of two shows; `nmpc-tuned` has the input at both ends of its constraint and the constraints on its rate of change active.
- The drawing's orange boxes agree with the counts of the page; both drawings agree with the code and with the prototype.
- The eight lines of the walkthrough's answer 3; "third of nine arguments" in answer 1; the three scripts' sizes.
- The references to Parnas, Hunt and Thomas, Fowler, Feathers and Beck, from memory only.
- None of the words that terms.md rules out by name was found outside code, labels and quotations: weights, torque, sample time, upright, tap, balancing, the cap, chatter, a run, horizon alone.
- No code of either repository was changed by the author; this review changed no file but this one, and its own scratch scripts were removed.
