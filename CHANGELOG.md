# Changelog

All notable changes to this plugin are recorded here. New entries are written by release-please from the Conventional Commit titles of merged pull requests (see [CONTRIBUTING.md](CONTRIBUTING.md#how-releases-happen)).

## [0.54.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.53.0...v0.54.0) (2026-12-31)


### Features

* warn after an hq commit when a stream outcome was not recorded ([#265](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/265)) ([8465434](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/84654347bc1b48157d71c1eec385cce934ab846c))

## [0.53.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.52.0...v0.53.0) (2026-12-30)


### Features

* keep a derived state of each stream, rebuilt from its diary ([#259](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/259)) ([7272bc2](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/7272bc2033de40cb7f3de669ed5b34f270b58dd2))

## [0.52.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.51.1...v0.52.0) (2026-12-29)


### Features

* follow long-running subjects as streams, in place of initiatives ([#256](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/256)) ([9d751ef](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/9d751efb62d128bf3b1592656888341457ca9708))

## [0.51.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.51.0...v0.51.1) (2026-12-27)


### Bug fixes

* accept a finished result written in an earlier turn ([#254](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/254)) ([de4d79e](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/de4d79ef7a59edd17c5277becdb169c8a8537163))

## [0.51.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.50.0...v0.51.0) (2026-12-26)


### Features

* make dispatched departments wait for their workers ([#250](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/250)) ([2c25bc9](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/2c25bc9af3acbe5399daaf5f15db8154f6c6d716))


### Bug fixes

* complete the approval rules for scheduled tasks ([#251](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/251)) ([c7283fe](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/c7283fe3d4ba7c813f28b319d4307860b53ba6fe))

## [0.50.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.49.3...v0.50.0) (2026-12-26)


### Features

* mark a finished result so a front end can open it ([#247](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/247)) ([df9699a](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/df9699aa16826fea6b84c3695b4924e737dd1be1))

## [0.49.3](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.49.2...v0.49.3) (2026-12-25)


### Bug fixes

* **session-start:** describe the app as a writer of scheduled results ([#245](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/245)) ([a14a5fa](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/a14a5fa6f0f16ebcc7c9dd7c2c8f0c739138a480))

## [0.49.2](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.49.1...v0.49.2) (2026-12-24)


### Bug fixes

* read the report of a scheduled run from its log ([#242](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/242)) ([9a206c0](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/9a206c055940c7dc7b5491a6d31f524f0abb6c77))

## [0.49.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.49.0...v0.49.1) (2026-12-24)


### Bug fixes

* accept scheduled task records written by the desktop app ([#240](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/240)) ([65abd1c](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/65abd1c042b582054a5072bfac3489f9b742b3d7))

## [0.49.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.48.0...v0.49.0) (2026-12-22)


### Features

* add the rules for scheduled tasks ([#238](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/238)) ([637da43](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/637da430ce4c3feaedcd30262487d11884d15137))

## [0.48.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.47.0...v0.48.0) (2026-12-22)


### Features

* add the schedule-task approval gate for scheduled tasks ([#236](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/236)) ([8b397fa](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/8b397faa0b78c38b89ff10c944de3f372bcdc2e7))


### Bug fixes

* **draft-skill:** move a draft when adding it and clean up leftovers ([#234](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/234)) ([54fc354](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/54fc35448e4b3f02bac739d1e638e58a5ba783d5))

## [0.47.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.46.0...v0.47.0) (2026-12-18)


### Features

* order the pending list by due date and let the CEO set an order ([#229](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/229)) ([d9a956c](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/d9a956c9bdd9aa4009fac7d7b0766f61c9109a94))

## [0.46.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.45.2...v0.46.0) (2026-12-17)


### Features

* add a due date to pending items and tasks ([#227](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/227)) ([838e5d5](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/838e5d549fdd95dbc383c3c93c5a4e1a6da62e39))

## [0.45.2](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.45.1...v0.45.2) (2026-12-16)


### Bug fixes

* remind to save unsaved hq records after compaction ([#224](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/224)) ([90fde54](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/90fde54ba6f945beaabdcc2c6544d329b4f85eef))

## [0.45.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.45.0...v0.45.1) (2026-12-15)


### Bug fixes

* refresh a resumed chapter card in the same turn ([#221](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/221)) ([ab0757c](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/ab0757ce169482d17aa53f8e51172e48b9df1442))

## [0.45.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.44.0...v0.45.0) (2026-12-15)


### Features

* **init-fleet:** ask and confirm, then render the hq with one script call ([#218](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/218)) ([9f051bb](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/9f051bb7ad7857ca639ba497f9c0561229f3a37c))

## [0.44.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.43.0...v0.44.0) (2026-12-15)


### Features

* **init-fleet:** render the hq from an answers file with a script ([#215](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/215)) ([43f2d20](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/43f2d20d10ba14bd12b77b6216a64a55176308e4))

## [0.43.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.42.0...v0.43.0) (2026-12-15)


### Features

* keep the hq as memory across compaction with two hooks ([#214](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/214)) ([3b9d0a8](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/3b9d0a82e0592796c0770f6ee60a1c1c44d0339d))


### Bug fixes

* **ci:** find the compaction hooks migration note after the release fold ([#217](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/217)) ([6104152](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/610415246c55c8107ac16689391df2c5088a0d19))

## [0.42.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.41.0...v0.42.0) (2026-12-15)


### Features

* guard department agents' own shell commands with a PreToolUse hook ([#209](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/209)) ([d73a295](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/d73a2954f44ab31f57b42b2058b704c8c58fed72))

## [0.41.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.40.2...v0.41.0) (2026-12-15)


### Features

* topic cards without states, with a line and period summaries ([#203](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/203)) ([915c894](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/915c89451ed5d44a0ba8fa41cc927c678d9ac7cd))


### Bug fixes

* **ci:** find the topic timeline migration note after the release fold ([#207](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/207)) ([329ee5a](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/329ee5abfcb62ce2ed8141851a4b23dc44353420))

## [0.40.2](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.40.1...v0.40.2) (2026-12-14)


### Bug fixes

* document the inbox hold flag ([#204](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/204)) ([eb2ac3e](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/eb2ac3eb4977a3862b855dd0e71eaa41e1f2be71))

## [0.40.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.40.0...v0.40.1) (2026-12-14)


### Bug fixes

* **agents:** departments wait for their workers before handing back ([#201](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/201)) ([67bf08f](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/67bf08f371461db8497785949541bf65ea48c433))

## [0.40.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.39.0...v0.40.0) (2026-12-14)


### Features

* chat chapters with thread cards and a resume message ([#196](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/196)) ([d23b611](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/d23b61137f901cdf9bc9d3515cb8330d97c82f03))

## [0.39.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.38.0...v0.39.0) (2026-12-12)


### Features

* **departments:** give each department its own reader and worker that carry its connected skills ([#193](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/193)) ([4aafcdc](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/4aafcdc8cc15bb4337cae3f02cb49cb66d5df25b))

## [0.38.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.37.0...v0.38.0) (2026-12-06)


### Features

* **skills:** record connected skills in company/skills.yaml ([#189](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/189)) ([629a5b8](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/629a5b87f1a018f4f0dbca72aa6e0a895e0c1206))

## [0.37.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.36.0...v0.37.0) (2026-12-05)


### Features

* optional owner marker on action lines of the pending list ([#188](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/188)) ([07482e7](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/07482e76063e6bc7366e730a286e7a5fb8cebfaa))

## [0.36.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.35.0...v0.36.0) (2026-12-05)


### Features

* department looks (icon, colour, picture) in company/looks.yaml ([#181](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/181)) ([a7aee38](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/a7aee3847abf76caa3767dd4def69e119343325f))

## [0.35.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.34.0...v0.35.0) (2026-12-05)


### ⚠ BREAKING CHANGES

* remove the CEO voice file and the draft-as-ceo skill ([#183](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/183))

### Features

* remove the CEO voice file and the draft-as-ceo skill ([#183](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/183)) ([53164ff](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/53164ffd59b2584801f987f022df221d57054cd4))

## [0.34.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.33.0...v0.34.0) (2026-12-05)


### Features

* **init-fleet:** setup path for users with their own system ([#175](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/175)) ([45c3ef2](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/45c3ef26ee7fe472f6096910e5373b2eb72ac6ff))

## [0.33.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.32.0...v0.33.0) (2026-12-05)


### Features

* **init-fleet:** express setup with documented defaults ([#174](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/174)) ([4e80c36](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/4e80c36628481c74194d228a1a0a273bb137df48))

## [0.32.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.31.0...v0.32.0) (2026-12-05)


### Features

* point app users to the connector editor ([#171](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/171)) ([8ac7a4b](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/8ac7a4b3d261ba40c9487a84171587fabb3bb28e))


### Bug fixes

* **init-fleet:** plainer onboarding for first-time users ([#170](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/170)) ([8eb4baf](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/8eb4baf4ceed2131367e21158ec673a94abe1e6d))

## [0.31.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.30.0...v0.31.0) (2026-12-05)


### Features

* address the CEO as "you" in the lines they read ([#164](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/164)) ([ded7563](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/ded7563c455ae9d3a4abdeab1feffefc314b0e5d))

## [0.30.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.29.0...v0.30.0) (2026-12-05)


### Features

* write the lines the CEO reads in the chat language ([#159](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/159)) ([590f80c](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/590f80c1acecee52a55e4263d6b1cbd85652010f))

## [0.29.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.28.0...v0.29.0) (2026-12-05)


### Features

* map terminal-only steps to app actions in app sessions ([#160](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/160)) ([7a02977](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/7a02977216d56a5a95a10570d44bcb9b856aa4f8))

## [0.28.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.27.0...v0.28.0) (2026-12-05)


### Features

* talk to the user in titles, keep codes internal ([#154](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/154)) ([5c85356](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/5c85356443c72cf8359fe2c41180778a0030e0ee))

## [0.27.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.26.1...v0.27.0) (2026-11-29)


### Features

* **templates:** shorten the instance claude.md under the boot budget ([#145](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/145)) ([e8d7ec2](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/e8d7ec2b6b47dacd1fdd3ec5929ec45a439b0b4e))

## [0.26.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.26.0...v0.26.1) (2026-11-29)


### Bug fixes

* **permissions:** allow pushes from product repo clones ([#144](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/144)) ([a2e58de](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/a2e58dede70f7d413675881f419e5dcad1a8091e))

## [0.26.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.25.1...v0.26.0) (2026-11-29)


### Features

* document the optional org icon file in the hq layout ([#143](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/143)) ([37199ca](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/37199cadbafc77fae8c722aae8110e993fb13fa5))

## [0.25.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.25.0...v0.25.1) (2026-11-25)


### Bug fixes

* keep GitHub mechanics out of chat for a non-technical CEO ([#132](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/132)) ([a3ee3f7](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/a3ee3f7522be0f669d5cac44139939f9e317e70d))

## [0.25.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.24.0...v0.25.0) (2026-11-25)


### Features

* **todo:** add optional categories to the CEO todo list ([#135](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/135)) ([cfd67f7](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/cfd67f7166fe42156d5422d56192d964d330dc08))


### Bug fixes

* let the chief of staff edit an existing scheduled task ([#134](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/134)) ([1b1418c](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/1b1418c1383a9f8b931087cedd425205a6869c7c))

## [0.24.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.23.0...v0.24.0) (2026-11-25)


### Features

* **hq-version:** warn when the plugin is installed in more than one scope ([#130](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/130)) ([671393a](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/671393aa62bff98ef1f094b75f5393915084ad87))

## [0.23.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.22.0...v0.23.0) (2026-11-21)


### Features

* **draft-as-ceo:** ask for the intended tone first when setting up the voice ([#117](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/117)) ([06c415d](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/06c415d1881f6be245df2263a8c25eb57ca7d9ab))


### Bug fixes

* **ci:** do not fail the release workflow when no release PR changed ([#121](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/121)) ([a63eecf](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/a63eecf0855e42454da931b4e790b42cd9656a76))
* **ci:** make releases fully automatic with a maintainer token and auto-merge ([#123](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/123)) ([150e1f3](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/150e1f39ea283e6ec95047d2d3fee2f24a1ceeb7))

## [0.22.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.21.0...v0.22.0) (2026-11-21)


### Features

* **draft-as-ceo:** default voice path and one draft format ([#113](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/113)) ([960ed89](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/960ed895892b868be2ea12f65561f9823ddbeca9))

## [0.21.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.20.0...v0.21.0) (2026-11-20)


### Features

* let the CEO define a voice for drafts written under their name ([#109](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/109)) ([11b4c4e](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/11b4c4ecd89a85b345ebcc94d012313e2b88217b))
* **tips:** add contextual tips file shown at session start ([#107](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/107)) ([ebd318e](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/ebd318e23ae30aee7b6d584a5677b1ad1f0b1d2b))

## [0.20.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.19.0...v0.20.0) (2026-11-19)


### Features

* **session-start:** add a quiet start for sessions renewed mid-chat ([#100](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/100)) ([2a6305f](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/2a6305f908a71616db28340c0f85191ab65d52d6))
* support parent and child items in the pending list and todo list ([#101](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/101)) ([0d24c05](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/0d24c059c54926f22a874ea629cfa42434936cf1))

## [0.19.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.18.0...v0.19.0) (2026-11-18)


### Features

* route department file writes through workers and limit Bash ([#96](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/96)) ([76c0289](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/76c0289b5297ff8873129a596f5043b95456e6db))

## [0.18.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.17.0...v0.18.0) (2026-11-18)


### Features

* let an org choose ask instead of deny for the destructive-command baseline ([#91](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/91)) ([ef498a8](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/ef498a84cdb1d1686b5a7d606650c16d003e0b10))
* put open work the chief of staff holds on the pending list ([#90](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/90)) ([fe36414](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/fe36414f55b6718c7d044af7d0b8cdb0f511e653))

## [0.17.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.16.0...v0.17.0) (2026-11-18)


### Features

* add an optional CEO todo list (company/todo.md, T codes) ([#79](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/79)) ([927e282](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/927e2820ba3900b6d8b5984118acc69db48a0ac0))
* close and reopen an org ([#82](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/82)) ([80a3548](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/80a35488c6f4342545faa14ab2654f46355ecb54))
* **init-fleet:** accept a setup answers file and add a dry run ([#83](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/83)) ([dc98d58](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/dc98d5833f7dd596f7c1508089a0fd7c38bc8ff4))
* rewrite state lines, append history to a log and check at write time ([#85](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/85)) ([cf82322](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/cf823221b3f3d20af955f81e60196f0d76b2c8c0))
* store the user's profile and word chat in plain terms for non-technical users ([#81](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/81)) ([f9f34bb](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/f9f34bb609ef1ea7fffc8440dea789c599c4a41d))

## [0.16.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.15.1...v0.16.0) (2026-11-18)


### Features

* **permissions:** allow notice-tier actions and deny destructive commands in every mode ([#76](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/76)) ([69e27ee](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/69e27eea307adc92ad9039eb186fc630aaefccf2))

## [0.15.1](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.15.0...v0.15.1) (2026-11-18)


### Bug fixes

* harden permission rules for git and gh ([#71](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/71)) ([480dd56](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/480dd5680cae05affd8a09b338e0ab6ce921c5d6))

## [0.15.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.14.0...v0.15.0) (2026-11-18)


### Features

* derive permission rules from the gates and record outward writes in the same turn ([#67](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/67)) ([28104e1](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/28104e145720bfae6fe267758c34cee7edef8440))

## [0.14.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.13.0...v0.14.0) (2026-11-17)


### Features

* tag pending items by kind, pre-allow plugin skills and check boot budgets with a script ([#63](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/63)) ([f90faed](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/f90faed5ebb99844e2f8ce996df15c399b3c1ca9))

## [0.13.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.12.0...v0.13.0) (2026-11-07)


### Features

* **departments:** archive a removed department's folder instead of deleting it ([#52](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/52)) ([2aaf12b](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/2aaf12b73d42c7c42d8a3f98f6084a6cd852a1d5))

## [0.12.0](https://github.com/ceo-of-agents/ceo-of-agents-core/compare/v0.11.0...v0.12.0) (2026-11-07)


### Features

* add initiative folders, document indexes and a hygiene step to the weekly brief ([#48](https://github.com/ceo-of-agents/ceo-of-agents-core/issues/48)) ([0b758b4](https://github.com/ceo-of-agents/ceo-of-agents-core/commit/0b758b4d8eb1536be38bef9b117a4f1270f99f29))

## 0.11.0 and earlier

Versions 0.1.1 to 0.11.0 were released before this file existed. What each of them changed is in [migrations/README.md](migrations/README.md#current-status), and each version from 0.2.0 has a migration file in [migrations/](migrations/).
