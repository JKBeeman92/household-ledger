# Changelog

## [1.3.1](https://github.com/JKBeeman92/household-ledger/compare/v1.3.0...v1.3.1) (2026-12-21)


### Bug Fixes

* **deps:** bump authlib from 1.9.11 to 1.9.12 ([#347](https://github.com/JKBeeman92/household-ledger/issues/347)) ([95c23e2](https://github.com/JKBeeman92/household-ledger/commit/95c23e202f1b15eaf91eb06f62f0bc195994b76d))
* **deps:** bump fastapi from 0.168.1 to 0.168.3 and python-multipart to 0.0.37 ([#346](https://github.com/JKBeeman92/household-ledger/issues/346)) ([479f181](https://github.com/JKBeeman92/household-ledger/commit/479f181ed157c37f7ec8618f06e62c8605a0b883))
* **deps:** bump uvicorn from 0.57.0 to 0.58.0 ([#348](https://github.com/JKBeeman92/household-ledger/issues/348)) ([5aa8841](https://github.com/JKBeeman92/household-ledger/commit/5aa8841732673d9186ef213d4691cd93ef17b74d))

## [1.3.0](https://github.com/JKBeeman92/household-ledger/compare/v1.2.0...v1.3.0) (2026-12-18)


### Features

* **export:** link "Envelopes that missed most" to each envelope's ledger rows ([#343](https://github.com/JKBeeman92/household-ledger/issues/343)) ([ae6738b](https://github.com/JKBeeman92/household-ledger/commit/ae6738b9ce3363b27bf943225f4f0413e2cda250))

## [1.2.0](https://github.com/JKBeeman92/household-ledger/compare/v1.1.0...v1.2.0) (2026-12-12)


### Features

* **dashboard:** sort and filter on the longer tables ([#337](https://github.com/JKBeeman92/household-ledger/issues/337)) ([43b9678](https://github.com/JKBeeman92/household-ledger/commit/43b967805e43c7a8b09d288c7b19bd86fe0db874))
* **export:** link a figure to the ledger rows behind it ([#338](https://github.com/JKBeeman92/household-ledger/issues/338)) ([d650087](https://github.com/JKBeeman92/household-ledger/commit/d65008775da4619dc77f512f96ea4ffe081189b9))

## [1.1.0](https://github.com/JKBeeman92/household-ledger/compare/v1.0.1...v1.1.0) (2026-12-12)


### Features

* **dashboard:** one budget item, month by month ([#335](https://github.com/JKBeeman92/household-ledger/issues/335)) ([26fbe42](https://github.com/JKBeeman92/household-ledger/commit/26fbe42e30e2da9db8886216811af6362235ad26))
* **review:** each budget item against its own average, with a suggested plan ([#333](https://github.com/JKBeeman92/household-ledger/issues/333)) ([2f7fb49](https://github.com/JKBeeman92/household-ledger/commit/2f7fb49fc1f6daf6f5b9df616643d2156e9003bd))
* **review:** judge sinking funds on what they cost over time ([#336](https://github.com/JKBeeman92/household-ledger/issues/336)) ([c105522](https://github.com/JKBeeman92/household-ledger/commit/c105522a38e34ec06ca0a51da891a5d7d419d84f))


### Bug Fixes

* **ux:** the five UX lows left after 1.0.0 ([#329](https://github.com/JKBeeman92/household-ledger/issues/329)) ([56bb6f9](https://github.com/JKBeeman92/household-ledger/commit/56bb6f9361d37e2d8a3388710257220b55ceda20))

## [1.0.1](https://github.com/JKBeeman92/household-ledger/compare/v1.0.0...v1.0.1) (2026-12-11)


### Bug Fixes

* **image:** refresh the Debian security layer on every build ([#322](https://github.com/JKBeeman92/household-ledger/issues/322)) ([0a8b255](https://github.com/JKBeeman92/household-ledger/commit/0a8b25592196e92c9a184828b63acefa09a7c187))

## [1.0.0](https://github.com/JKBeeman92/household-ledger/compare/v0.9.0...v1.0.0) (2026-12-03)


### ⚠ BREAKING CHANGES

* run the bundled database on Postgres 18 ([#257](https://github.com/JKBeeman92/household-ledger/issues/257))

### Features

* **checkin:** say when a finished month has been restated since its check-in ([#308](https://github.com/JKBeeman92/household-ledger/issues/308)) ([7d64790](https://github.com/JKBeeman92/household-ledger/commit/7d647904d0f6acbe6126b67a7898b46a7a500aaa))
* generate a sample household of any length (--years), for the 10-year scale check ([#263](https://github.com/JKBeeman92/household-ledger/issues/263)) ([e66825f](https://github.com/JKBeeman92/household-ledger/commit/e66825f6c6ebbf8db4e0c307b3d974ac688b7bbb))
* **motion:** add a Lively, Calm and Still switch to the header and the sign-in page ([#296](https://github.com/JKBeeman92/household-ledger/issues/296)) ([a0e9412](https://github.com/JKBeeman92/household-ledger/commit/a0e9412ffad6561029b8014163d5318ddd5694d6))
* **motion:** ambient sign-in and seal motion, a busy sweep, kit motion checks and example kits ([#298](https://github.com/JKBeeman92/household-ledger/issues/298)) ([a2ce629](https://github.com/JKBeeman92/household-ledger/commit/a2ce629ec069ce462cd83a74dd85c29836b3c843))
* **motion:** hover, focus and press feedback on every control, fades for tips and popovers ([#297](https://github.com/JKBeeman92/household-ledger/issues/297)) ([6390e6c](https://github.com/JKBeeman92/household-ledger/commit/6390e6cf5ffaef5a54bd5a8c5ae5a22b5380f9f5))
* **motion:** put every animation behind one data-motion switch and kit motion tokens ([#295](https://github.com/JKBeeman92/household-ledger/issues/295)) ([2886948](https://github.com/JKBeeman92/household-ledger/commit/2886948af32f8d5bff58051dc133ae092dbcd461))
* run the bundled database on Postgres 18 ([#257](https://github.com/JKBeeman92/household-ledger/issues/257)) ([504d569](https://github.com/JKBeeman92/household-ledger/commit/504d56940fdf2dce471f0c3d3f713abeb840b38c))
* suggest a feature from inside the app (a prefilled GitHub issue for triage) ([#271](https://github.com/JKBeeman92/household-ledger/issues/271)) ([cf46ef0](https://github.com/JKBeeman92/household-ledger/commit/cf46ef03c55e60bb97019d5d2171247c25db3fa2))
* **tokens:** an agent scope that reads only what MCP serves; say plainly what each scope reads ([#312](https://github.com/JKBeeman92/household-ledger/issues/312)) ([b1e510b](https://github.com/JKBeeman92/household-ledger/commit/b1e510bd4b67f95faed876ea05c0646072f394d3))


### Bug Fixes

* /logout is a POST; /healthz joins the interface; checkin.completed is listed ([#291](https://github.com/JKBeeman92/household-ledger/issues/291)) ([7fccf6f](https://github.com/JKBeeman92/household-ledger/commit/7fccf6f7b73caf8e88c05e4da37ee51682729500))
* **copy:** a short dated missing-months banner, honest first-run steps, plain words for setup states ([#309](https://github.com/JKBeeman92/household-ledger/issues/309)) ([1593055](https://github.com/JKBeeman92/household-ledger/commit/159305556ee01e5cf6977723baba6ccd38f96f21))
* **dashboard:** compare like with like across years and events, and label what a period covers ([#310](https://github.com/JKBeeman92/household-ledger/issues/310)) ([f705eed](https://github.com/JKBeeman92/household-ledger/commit/f705eeddcdd25df7700b4b04ab5a67711bc3e95b))
* **dashboard:** judge savings one way on a page and say what spend, kept and take-home mean ([#305](https://github.com/JKBeeman92/household-ledger/issues/305)) ([64b0a95](https://github.com/JKBeeman92/household-ledger/commit/64b0a9568907cfd5210c1ac48a095af233440be7))
* **dashboard:** show a phone that more tabs exist, keep the chosen tab in view, mend empty charts ([#311](https://github.com/JKBeeman92/household-ledger/issues/311)) ([3a3d9b4](https://github.com/JKBeeman92/household-ledger/commit/3a3d9b41ba9a2d5b2f36ddb6cf4769aadb59774d))
* keep account names out of MCP and the review (1.0.0 security pass) ([#264](https://github.com/JKBeeman92/household-ledger/issues/264)) ([18b2d03](https://github.com/JKBeeman92/household-ledger/commit/18b2d03ac07476513c9396482c2f9231c1219590))
* **networth:** hold back the what-happened split until balances are confirmed ([#307](https://github.com/JKBeeman92/household-ledger/issues/307)) ([f8917ed](https://github.com/JKBeeman92/household-ledger/commit/f8917ed8bf6336b166a546ad712b82a48d2fc16a))
* Postgres 18 upgrade steps from the home-lab rehearsal; a fixed /api/datasets order ([#265](https://github.com/JKBeeman92/household-ledger/issues/265)) ([58f3a57](https://github.com/JKBeeman92/household-ledger/commit/58f3a570d19f5373b4c25501f4c5101ff78552bf))
* **static:** version static assets and revalidate brand files so pages and CSS stay paired ([#313](https://github.com/JKBeeman92/household-ledger/issues/313)) ([be86711](https://github.com/JKBeeman92/household-ledger/commit/be86711a8d1695c789b781603dbbbc5624e1ed38))
* tighten outbound URL checks, word-boundary merchant rules and other small backend faults ([#303](https://github.com/JKBeeman92/household-ledger/issues/303)) ([420bbb4](https://github.com/JKBeeman92/household-ledger/commit/420bbb44f6b0ead7c9e46f77ff97bccb2bbbe74b))
* **upload:** plain reasons for a rejected file, macOS zips load, uploads stop blocking the server ([#302](https://github.com/JKBeeman92/household-ledger/issues/302)) ([e6ba632](https://github.com/JKBeeman92/household-ledger/commit/e6ba6320513ede23ae666a0fd259461f3fb040dc))
* **ux:** a role can be set to "none" without JSON; rule keys use the check-in's words ([#286](https://github.com/JKBeeman92/household-ledger/issues/286)) ([b4c8e9a](https://github.com/JKBeeman92/household-ledger/commit/b4c8e9a44e098cb9b4bd4cbe53e69ad1aa44c6b6))
* **ux:** a shorter phone header, a 44px skip link and one footer ([#267](https://github.com/JKBeeman92/household-ledger/issues/267)) ([694f98d](https://github.com/JKBeeman92/household-ledger/commit/694f98dd7bab4895abf36452f96518c8d70a04ac))
* **ux:** app.css uses its tokens (no visible change) ([#270](https://github.com/JKBeeman92/household-ledger/issues/270)) ([e5534d8](https://github.com/JKBeeman92/household-ledger/commit/e5534d8ef2c6e129460e991059f8ff3c3c296070))
* **ux:** balances and checklist stamp only exceptions, one primary, no "Confirm" button ([#278](https://github.com/JKBeeman92/household-ledger/issues/278)) ([eb5e081](https://github.com/JKBeeman92/household-ledger/commit/eb5e08112fe38c793e5cf2c69159915c352f21d2))
* **ux:** chart findings say when a series is hidden; goal waypoints legible on phones ([#290](https://github.com/JKBeeman92/household-ledger/issues/290)) ([f7cf81a](https://github.com/JKBeeman92/household-ledger/commit/f7cf81a9eb6582058f7461038e9362941f8ef57f))
* **ux:** check-in pace shown once, Year in review as lists, Look ahead pace in short rows ([#272](https://github.com/JKBeeman92/household-ledger/issues/272)) ([8959b21](https://github.com/JKBeeman92/household-ledger/commit/8959b21e4d4f48f5c81966d85ae8923719af8ed9))
* **ux:** dashboard names and tables: Net kept heads, the est. marker, the Quarter empty state ([#289](https://github.com/JKBeeman92/household-ledger/issues/289)) ([50d4b91](https://github.com/JKBeeman92/household-ledger/commit/50d4b91e270d320238a9916e1ead65f69b93be8b))
* **ux:** day chart axis contrast; brand_check covers chart lines and row grounds ([#269](https://github.com/JKBeeman92/household-ledger/issues/269)) ([b321aef](https://github.com/JKBeeman92/household-ledger/commit/b321aef24b084901253e8615a109b57c99cd0911))
* **ux:** every flash says its verdict in words, not colour alone ([#268](https://github.com/JKBeeman92/household-ledger/issues/268)) ([d4ff5b9](https://github.com/JKBeeman92/household-ledger/commit/d4ff5b99b0d0e98db2d58c71ffa8fcff9fa6c322))
* **ux:** grid save message and Rebuild now beside the grid; the yearly bills button word ([#287](https://github.com/JKBeeman92/household-ledger/issues/287)) ([4ea6610](https://github.com/JKBeeman92/household-ledger/commit/4ea6610f39c46af38215cb0c96516ff4071b33b7))
* **ux:** household form errors in plain words, under their own field ([#284](https://github.com/JKBeeman92/household-ledger/issues/284)) ([aed18f7](https://github.com/JKBeeman92/household-ledger/commit/aed18f71d0e639817dee25dbcb171257f6d86149))
* **ux:** keep #fragment links in place on phones; name the review-context preview button ([#266](https://github.com/JKBeeman92/household-ledger/issues/266)) ([9dbb767](https://github.com/JKBeeman92/household-ledger/commit/9dbb7676e1d65eff04a2b14b6162bb3341bb06e7))
* **ux:** Last month Detail shows Suggested plan where a phone sees it ([#273](https://github.com/JKBeeman92/household-ledger/issues/273)) ([a419782](https://github.com/JKBeeman92/household-ledger/commit/a419782687bdf8652647266c6a2dcbe5db0a2da7))
* **ux:** Loaded months: Budget month heads, numeric heads, a filter, phone-size links ([#277](https://github.com/JKBeeman92/household-ledger/issues/277)) ([c606a0f](https://github.com/JKBeeman92/household-ledger/commit/c606a0f62d83fd2b9e093218417c34020330c9e9))
* **ux:** mapping draft preview and CPI estimate wording ([#288](https://github.com/JKBeeman92/household-ledger/issues/288)) ([e765cfd](https://github.com/JKBeeman92/household-ledger/commit/e765cfde2e49f9c8a7602b6c1cee4f40e521b943))
* **ux:** one time-zone convention for stored times (UTC, labelled) ([#283](https://github.com/JKBeeman92/household-ledger/issues/283)) ([94f050f](https://github.com/JKBeeman92/household-ledger/commit/94f050f91e38e8dfb7b76f2cc2e6f716ee62ace2))
* **ux:** release review: goal words clear of series, balances fit, confirm page states ([#293](https://github.com/JKBeeman92/household-ledger/issues/293)) ([ff70252](https://github.com/JKBeeman92/household-ledger/commit/ff7025249d31a27f4f314d543849d019a53dd1a8))
* **ux:** review errors in plain words; mark the spare section; panel h3 on the scale ([#280](https://github.com/JKBeeman92/household-ledger/issues/280)) ([f29d025](https://github.com/JKBeeman92/household-ledger/commit/f29d025212d2a2a7ebe14caec3feb9264ea513a3))
* **ux:** Reviews list and history: one empty state, a plain provider line, status chips ([#279](https://github.com/JKBeeman92/household-ledger/issues/279)) ([d218cc3](https://github.com/JKBeeman92/household-ledger/commit/d218cc344516c7f534eae1acc924931e38aad85e))
* **ux:** say why controls are locked during a rebuild; one status line; results as chips ([#276](https://github.com/JKBeeman92/household-ledger/issues/276)) ([05104ec](https://github.com/JKBeeman92/household-ledger/commit/05104ec9da6b588de6a58b4f06e62927973ff33b))
* **ux:** Settings sub-tabs scroll sideways on phones; tab names read cleanly ([#285](https://github.com/JKBeeman92/household-ledger/issues/285)) ([ec39366](https://github.com/JKBeeman92/household-ledger/commit/ec39366f59e68a61c7bfa64ac392ee65ba5005bd))
* **ux:** Sources returns to the profile you saved ([#282](https://github.com/JKBeeman92/household-ledger/issues/282)) ([a776214](https://github.com/JKBeeman92/household-ledger/commit/a776214a7b04acc6ad5b7c59aa803d9fc890dc86))
* **ux:** the source-profile page leads with the task; errors sit under kind and month ([#275](https://github.com/JKBeeman92/household-ledger/issues/275)) ([67c11c5](https://github.com/JKBeeman92/household-ledger/commit/67c11c5e64fbf537a6f6cba91fdde2bfc97546c9))
* **ux:** Tokens and Webhooks: empty states, plain flashes, a reload-safe token, long lists ([#281](https://github.com/JKBeeman92/household-ledger/issues/281)) ([11e0d40](https://github.com/JKBeeman92/household-ledger/commit/11e0d4081f67bf6475be19b68f87bc2f73928712))

## [0.9.0](https://github.com/JKBeeman92/household-ledger/compare/v0.8.0...v0.9.0) (2026-12-01)


### Features

* before and after a life event, and the household's new normal ([#232](https://github.com/JKBeeman92/household-ledger/issues/232)) ([d7de8f6](https://github.com/JKBeeman92/household-ledger/commit/d7de8f6d3a155f05f434fd6d40c70ff5de3ef132))
* each person's share at the check-in: a by_person dataset and a By person block ([#233](https://github.com/JKBeeman92/household-ledger/issues/233)) ([19a2a78](https://github.com/JKBeeman92/household-ledger/commit/19a2a7865eac386190631bf5d2375dfd1b96a160))
* flag months where one item's inflow is many times its usual size (pass-through money) ([#224](https://github.com/JKBeeman92/household-ledger/issues/224)) ([2b41ed0](https://github.com/JKBeeman92/household-ledger/commit/2b41ed078b20d3c694011d2ec55b420b7a064d1c))
* load a back catalogue from any budget tool through the saved source profiles ([#226](https://github.com/JKBeeman92/household-ledger/issues/226)) ([453908f](https://github.com/JKBeeman92/household-ledger/commit/453908fc66dacb2b4bb53071b97060d244e5f4d2))
* new normal switches at six months, one averaging window, a twelve-month cap ([#242](https://github.com/JKBeeman92/household-ledger/issues/242)) ([3056a69](https://github.com/JKBeeman92/household-ledger/commit/3056a69f6c588d637e9c3265799d5b12645971a4))
* one appearance system for charts: a colour and a hide switch for each name ([#225](https://github.com/JKBeeman92/household-ledger/issues/225)) ([a7b3ee2](https://github.com/JKBeeman92/household-ledger/commit/a7b3ee2b5d556214c307ead49d5b69d2667d0f4e))
* python -m app.admin new-token, list-tokens and revoke-token for headless installs ([#250](https://github.com/JKBeeman92/household-ledger/issues/250)) ([2588e20](https://github.com/JKBeeman92/household-ledger/commit/2588e20521ec37a6395c943b0302154fe4ab38ab))
* retire the hide switch for life-event kinds; On the chart is the one way off ([#241](https://github.com/JKBeeman92/household-ledger/issues/241)) ([2b64557](https://github.com/JKBeeman92/household-ledger/commit/2b64557d12a8daa77cd2260501a4b416f8a34bb6))
* the MCP endpoint on the mcp 2.x SDK ([#223](https://github.com/JKBeeman92/household-ledger/issues/223)) ([e31b460](https://github.com/JKBeeman92/household-ledger/commit/e31b46086e657aa884458dfa583a1c8a283d5ff2))
* tidy life events on the timeline: merged markers, chips, an on-the-chart switch, coming up ([#231](https://github.com/JKBeeman92/household-ledger/issues/231)) ([893b456](https://github.com/JKBeeman92/household-ledger/commit/893b456b8f7e115abb928be37a911bc1cead54f7))


### Bug Fixes

* settle the 0.9.0 release UX review: one name per thing, labels, keys ([#234](https://github.com/JKBeeman92/household-ledger/issues/234)) ([c04f771](https://github.com/JKBeeman92/household-ledger/commit/c04f7710fcd2d968d271753960c50cf4533f28b9))
* **ux:** 0.9.0 release review, dashboard and check-in ([#254](https://github.com/JKBeeman92/household-ledger/issues/254)) ([35f1c4f](https://github.com/JKBeeman92/household-ledger/commit/35f1c4f380c33bdecfe2d3a01157a096c59f848a))
* **ux:** 0.9.0 release review, Settings, Sources and Close a month ([#253](https://github.com/JKBeeman92/household-ledger/issues/253)) ([14c377a](https://github.com/JKBeeman92/household-ledger/commit/14c377a039939d8bedbd68c5844d0ebf1183069f))

## [0.8.0](https://github.com/JKBeeman92/household-ledger/compare/v0.7.0...v0.8.0) (2026-11-17)


### Features

* a look ahead: where the current pace leads in 3, 12 and 36 months ([#212](https://github.com/JKBeeman92/household-ledger/issues/212)) ([f74e8f1](https://github.com/JKBeeman92/household-ledger/commit/f74e8f17dfdfdb392027ed7ee62e953f9f6c6d28))
* an annual check-in: a yearly checklist and the year in review ([#213](https://github.com/JKBeeman92/household-ledger/issues/213)) ([e6befbe](https://github.com/JKBeeman92/household-ledger/commit/e6befbef9c093a691a2f112ba27a2fcbd1288a7e))
* planned purchases: goals with an amount and a date, and whether the pace gets there ([#211](https://github.com/JKBeeman92/household-ledger/issues/211)) ([a382d2c](https://github.com/JKBeeman92/household-ledger/commit/a382d2c0ab9376538b6ec30492c63fa37f419b02))
* the yearly withholding check: each tax year's outcome and the trend in the year in review ([#214](https://github.com/JKBeeman92/household-ledger/issues/214)) ([9326d12](https://github.com/JKBeeman92/household-ledger/commit/9326d12f8f17d94802426b385ca1179abc78030c))


### Bug Fixes

* restoring a hand-added yearly bill brings it back with its values ([#209](https://github.com/JKBeeman92/household-ledger/issues/209)) ([5fd3fae](https://github.com/JKBeeman92/household-ledger/commit/5fd3faea6912e257f27dd0eca78f5ed36a3072d6))

## [0.7.0](https://github.com/JKBeeman92/household-ledger/compare/v0.6.0...v0.7.0) (2026-11-13)


### Features

* a decisions log: what we decided at the check-in, and whether it happened ([#198](https://github.com/JKBeeman92/household-ledger/issues/198)) ([b08147f](https://github.com/JKBeeman92/household-ledger/commit/b08147f93e8008351129e302baaea0a7396ed8dd))
* dashboard charts as fixes, courses and waypoints, with a table for every chart ([#201](https://github.com/JKBeeman92/household-ledger/issues/201)) ([a2908df](https://github.com/JKBeeman92/household-ledger/commit/a2908df669da5fa9e4e28f4d186f76b8f84f57cf))
* estimated payoff per debt at last month's payment, and a coming_up dataset ([#196](https://github.com/JKBeeman92/household-ledger/issues/196)) ([f035de3](https://github.com/JKBeeman92/household-ledger/commit/f035de3ac5efab0e904ef43edff0c041062df657))
* estimated tax set-aside at the check-in ([#202](https://github.com/JKBeeman92/household-ledger/issues/202)) ([d5e80d5](https://github.com/JKBeeman92/household-ledger/commit/d5e80d52d8c08098ce1b2deb422ad10e51ca8762))
* one formatter for money, dates and months on every server-rendered page ([#195](https://github.com/JKBeeman92/household-ledger/issues/195)) ([bfc931f](https://github.com/JKBeeman92/household-ledger/commit/bfc931fc6d2c62c9e50807af8fc71686fbcb451e))
* the dashboard in keeping with the design system: stamps, sheets, glyphs, page turns ([#205](https://github.com/JKBeeman92/household-ledger/issues/205)) ([1a9e1ab](https://github.com/JKBeeman92/household-ledger/commit/1a9e1abb3882b811cc491444c3f504d93264b9e2))
* the quarter at the check-in, on the dashboard and in the review ([#203](https://github.com/JKBeeman92/household-ledger/issues/203)) ([6160499](https://github.com/JKBeeman92/household-ledger/commit/61604995dededa75dbfa793d907737c074198b83))
* yearly bills: what's due in the next three months, and whether the sinking funds hold it ([#200](https://github.com/JKBeeman92/household-ledger/issues/200)) ([95742c3](https://github.com/JKBeeman92/household-ledger/commit/95742c317af6721b67295ba8fe7844dbc2094798))


### Bug Fixes

* one name for each act on Reviews and the check-in, and a way forward from every dead end ([#199](https://github.com/JKBeeman92/household-ledger/issues/199)) ([0f95a50](https://github.com/JKBeeman92/household-ledger/commit/0f95a50fb96728f042c1c63806743a6c86c8eb48))
* Settings and Close a month in keeping with the design system ([#204](https://github.com/JKBeeman92/household-ledger/issues/204)) ([d8a7daa](https://github.com/JKBeeman92/household-ledger/commit/d8a7daa475935a4d5aa010cff944ad2b2ccfe6b1))
* the 0.7.0 UX critique's findings, focus after check-in actions, and a cheaper ux-critique ([#208](https://github.com/JKBeeman92/household-ledger/issues/208)) ([09518d0](https://github.com/JKBeeman92/household-ledger/commit/09518d0cebad0e51a6de83b9505c316bf2b4a60a))

## [0.6.0](https://github.com/JKBeeman92/household-ledger/compare/v0.5.0...v0.6.0) (2026-11-12)


### ⚠ BREAKING CHANGES

* the container image moves from ghcr.io/jkbeeman92/household-ledger to ghcr.io/jkbeeman92/bearings. Change the image in docker-compose.yml (docs/UPGRADING.md).

### Features

* Bearings, a design system and a new default brand kit ([#194](https://github.com/JKBeeman92/household-ledger/issues/194)) ([5e379bf](https://github.com/JKBeeman92/household-ledger/commit/5e379bf042dc406d716ce9b9e72f6551238d2534))
* count pre-tax saving in a second savings rate and in net worth's split ([#188](https://github.com/JKBeeman92/household-ledger/issues/188)) ([2bde60a](https://github.com/JKBeeman92/household-ledger/commit/2bde60ad938f89fe2121e7a352053f70be24e84b))
* debt-to-income on Last month and Goals, with optional caps ([#185](https://github.com/JKBeeman92/household-ledger/issues/185)) ([ed04925](https://github.com/JKBeeman92/household-ledger/commit/ed04925210497c5e5a088e4c680c9f5b48cc9917))
* emergency-fund coverage on Last month and Goals ([#187](https://github.com/JKBeeman92/household-ledger/issues/187)) ([28ba28e](https://github.com/JKBeeman92/household-ledger/commit/28ba28e84087442caba3d234cdc1a00aa707e96c))
* long lists end their panel; Settings gets sub-tabs, debt types their own ([#184](https://github.com/JKBeeman92/household-ledger/issues/184)) ([bc10c9a](https://github.com/JKBeeman92/household-ledger/commit/bc10c9acb9e8db497a6098340263f31830ab9751))
* net worth on Last month and Position, split into what you did and what happened ([#186](https://github.com/JKBeeman92/household-ledger/issues/186)) ([6c72ee0](https://github.com/JKBeeman92/household-ledger/commit/6c72ee04ffc58d4ba8aaba56e9d8e9c78607d56f))
* record month-end balances for debts and assets ([#182](https://github.com/JKBeeman92/household-ledger/issues/182)) ([1b2d18b](https://github.com/JKBeeman92/household-ledger/commit/1b2d18b2c42d11c238ce912170de3a5af22251cd))
* the monthly check-in, one guided, resumable page per month ([#189](https://github.com/JKBeeman92/household-ledger/issues/189)) ([a4ae05d](https://github.com/JKBeeman92/household-ledger/commit/a4ae05d5220dfe20807b8d54bbf9f955afe83293))

## [0.5.0](https://github.com/JKBeeman92/household-ledger/compare/v0.4.0...v0.5.0) (2026-11-12)


### Features

* a tool-neutral internal format, with EveryDollar as one built-in source profile ([#180](https://github.com/JKBeeman92/household-ledger/issues/180)) ([d270011](https://github.com/JKBeeman92/household-ledger/commit/d2700112838fa11816ccb53265e73ecf0e46c49d))
* category and item roles in rules, so no chart depends on a name typed in the code ([#177](https://github.com/JKBeeman92/household-ledger/issues/177)) ([f42d94d](https://github.com/JKBeeman92/household-ledger/commit/f42d94da6386c85b424890259abd79f40cc48edf))
* debt types, and a Debts tab you can order, group and hide ([#181](https://github.com/JKBeeman92/household-ledger/issues/181)) ([5c35846](https://github.com/JKBeeman92/household-ledger/commit/5c35846e1638dc246ee554ab2b8e6e9be544b921))
* define categories and canonical items once, so a rename is one edit ([#179](https://github.com/JKBeeman92/household-ledger/issues/179)) ([81d1c82](https://github.com/JKBeeman92/household-ledger/commit/81d1c82f7b36e1138acd772af71b640d48f96efc))
* optional kind and person on life events, so the timeline can group or filter them ([#176](https://github.com/JKBeeman92/household-ledger/issues/176)) ([275d05e](https://github.com/JKBeeman92/household-ledger/commit/275d05e808f3fa55b3aa8c70e399492c0e2f257a))

## [0.4.0](https://github.com/JKBeeman92/household-ledger/compare/v0.3.0...v0.4.0) (2026-11-11)


### Features

* a headless admin command line for mapping, rules, events, goals and rebuild ([#135](https://github.com/JKBeeman92/household-ledger/issues/135)) ([f8349bf](https://github.com/JKBeeman92/household-ledger/commit/f8349bf2c57a960193c31e36103af4a76106b343))
* draft an item mapping from the budget groups, and flag names that drift between years ([#134](https://github.com/JKBeeman92/household-ledger/issues/134)) ([770def3](https://github.com/JKBeeman92/household-ledger/commit/770def31cf3427fed7b4ef0fa981947ea49fdfc0))
* export every setting as one zip in the seed-directory shape, and start a new install from it ([#173](https://github.com/JKBeeman92/household-ledger/issues/173)) ([c38af64](https://github.com/JKBeeman92/household-ledger/commit/c38af64490a483f13f45264cacb684bace3c7404)), closes [#160](https://github.com/JKBeeman92/household-ledger/issues/160)
* warn when a BRAND_DIR theme lacks a contract token or fails a contrast pair ([#137](https://github.com/JKBeeman92/household-ledger/issues/137)) ([8324fa3](https://github.com/JKBeeman92/household-ledger/commit/8324fa33bf96931ebd6057efa42acb92acf128c6))


### Bug Fixes

* collapse the life-event list under the timeline behind a count ([#172](https://github.com/JKBeeman92/household-ledger/issues/172)) ([82e911f](https://github.com/JKBeeman92/household-ledger/commit/82e911f200dca81cc0270f5625a5a026d65cef92)), closes [#139](https://github.com/JKBeeman92/household-ledger/issues/139)
* log the client without ":0" and the proxy it came through, in text and JSON alike ([#136](https://github.com/JKBeeman92/household-ledger/issues/136)) ([ebfdc4b](https://github.com/JKBeeman92/household-ledger/commit/ebfdc4bf37fdfb543e808912b3b5d83fc153b8aa))

## [0.3.0](https://github.com/JKBeeman92/household-ledger/compare/v0.2.0...v0.3.0) (2026-11-11)


### Features

* a first-run dashboard with the sample household, a Reviews page of reviews, one tab style ([#130](https://github.com/JKBeeman92/household-ledger/issues/130)) ([a5cbff4](https://github.com/JKBeeman92/household-ledger/commit/a5cbff4fa793a949e801f761805e7f3a97aac107))
* a period filter for the dashboard's timelines ([#117](https://github.com/JKBeeman92/household-ledger/issues/117)) ([ada1479](https://github.com/JKBeeman92/household-ledger/commit/ada1479a1e8285ccb4757eba5b03b4f7a7085e77))
* every chart's figures as a table, and labels that state the data's span ([#128](https://github.com/JKBeeman92/household-ledger/issues/128)) ([7b8933f](https://github.com/JKBeeman92/household-ledger/commit/7b8933fdc46c077a188a7cd6504ec9df44a8b163))
* headline summaries, and colours that know savings and debt want more ([#126](https://github.com/JKBeeman92/household-ledger/issues/126)) ([54bb8e9](https://github.com/JKBeeman92/household-ledger/commit/54bb8e918af38db3204e742220b20db4ef425c46))
* layout pass on every page (text beside charts, tabs, ≤2.5 screens) with chart motion and hover highlighting ([#115](https://github.com/JKBeeman92/household-ledger/issues/115)) ([47c6308](https://github.com/JKBeeman92/household-ledger/commit/47c6308f196a3cb68afc9809f4478c0fa819aa1b))
* say when settings changed since the last rebuild, with a Rebuild now button ([#114](https://github.com/JKBeeman92/household-ledger/issues/114)) ([b87225b](https://github.com/JKBeeman92/household-ledger/commit/b87225b9e93b1573d9adefd87bcbe5876b693878))
* Settings and Close a month for editors who do not read JSON ([#127](https://github.com/JKBeeman92/household-ledger/issues/127)) ([2c74332](https://github.com/JKBeeman92/household-ledger/commit/2c74332df3e2dc2d70e9c60cc8e06a0c4c3ab4eb))
* write month-close reviews in the background, like rebuilds ([#129](https://github.com/JKBeeman92/household-ledger/issues/129)) ([adbd7fa](https://github.com/JKBeeman92/household-ledger/commit/adbd7fa5cc06a6b3fa9d7a0cca7d135f5c0113a9))


### Bug Fixes

* act on the UX review's verified findings ([#119](https://github.com/JKBeeman92/household-ledger/issues/119)) ([4865cef](https://github.com/JKBeeman92/household-ledger/commit/4865cef1162db8453ec4ec7f098418dc5bac3b54))
* install httpx2 so Authlib stops warning that httpx is deprecated at every start ([#104](https://github.com/JKBeeman92/household-ledger/issues/104)) ([55567ff](https://github.com/JKBeeman92/household-ledger/commit/55567ff690c95c5515f49dc64ca9de8e4c5efe71))
* phone first screen, radar labels, plain CPI and review wording ([#131](https://github.com/JKBeeman92/household-ledger/issues/131)) ([c6d0bae](https://github.com/JKBeeman92/household-ledger/commit/c6d0bae2ab49cfc132e6e68de5f0fc0b19d65484))
* raise the review token limit, and say why a review reply could not be read ([#112](https://github.com/JKBeeman92/household-ledger/issues/112)) ([b8f74cb](https://github.com/JKBeeman92/household-ledger/commit/b8f74cb05ef95551acc11aecd1c50c29907abbe3))
* say that a start-up import stored its files when only the rebuild failed ([#103](https://github.com/JKBeeman92/household-ledger/issues/103)) ([9c29c3f](https://github.com/JKBeeman92/household-ledger/commit/9c29c3fdf60cfc708e12acac7dcbf12b484ad9ff))
* show that a review is being generated, and send it only once ([#113](https://github.com/JKBeeman92/household-ledger/issues/113)) ([9ba396b](https://github.com/JKBeeman92/household-ledger/commit/9ba396b16e8112b8f6e21541ba9a03c2dadd9d41))

## [0.2.0](https://github.com/JKBeeman92/household-ledger/compare/v0.1.0...v0.2.0) (2026-11-10)


### ⚠ BREAKING CHANGES

* make the remaining household-specific defaults configurable ([#97](https://github.com/JKBeeman92/household-ledger/issues/97))

### Features

* accept any budget tool's transactions and budget files through a column mapping ([#100](https://github.com/JKBeeman92/household-ledger/issues/100)) ([51eac50](https://github.com/JKBeeman92/household-ledger/commit/51eac506d5663d9ad9fc237c6d91de4e44dcbf0c))
* Homestead default brand with a house-ledger-dollar mark; Red Book example kit ([#99](https://github.com/JKBeeman92/household-ledger/issues/99)) ([830b8a3](https://github.com/JKBeeman92/household-ledger/commit/830b8a391f1f4acd519197f6d5dec6e98a093d85))
* make the remaining household-specific defaults configurable ([#97](https://github.com/JKBeeman92/household-ledger/issues/97)) ([7dd3bcd](https://github.com/JKBeeman92/household-ledger/commit/7dd3bcd1ff7766db57eead932d121e07cff58227))
* War of the Ring example kit; deployment docs and 0.2.0 upgrade notes ([#101](https://github.com/JKBeeman92/household-ledger/issues/101)) ([24de1be](https://github.com/JKBeeman92/household-ledger/commit/24de1bedca8d0964b38eb1da5916ef6df6bc223d))

## 0.1.0 (2026-11-10)


### Features

* Household Ledger, a self-hosted household budget dashboard ([63dbec2](https://github.com/JKBeeman92/household-ledger/commit/63dbec25ea1254a014ef8f8e35908220aa9f0ac4))


### Miscellaneous Chores

* restart versioning at 0.1.0 ([#94](https://github.com/JKBeeman92/household-ledger/issues/94)) ([e408982](https://github.com/JKBeeman92/household-ledger/commit/e4089827f77db0d2010b35f7f87e2b1df079d62c))

## Changelog
