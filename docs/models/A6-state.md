# A6. State machine diagram

**Caption:** This state machine supports PP-2 and PP-5. The entity is Dataset, from write-once upload through de-identified AnalysisReady.

```mermaid
stateDiagram-v2
    [*] --> Uploaded : upload / record uploaded
    Uploaded --> Checked : check [shape ok] / record checked
    Uploaded --> CheckFailed : check [shape bad] / record checkFailed
    Checked --> Processing : process
    Processing --> AnalysisReady : deIdentify [identifiers handled] / write analysisObjectId
    Processing --> ProcessFailed : deIdentify [blocking error] / record processFailed
    CheckFailed --> [*]
    ProcessFailed --> [*]
    AnalysisReady --> [*]
```

![Dataset state machine](A6-state.png)

Six states: Uploaded, Checked, CheckFailed, Processing, AnalysisReady, ProcessFailed. Initial and final pseudostates included. Failure paths: CheckFailed and ProcessFailed. Guards and actions appear on check and deIdentify.

There is no transition that overwrites `originObjectId`. AnalysisReady writes a **new** `analysisObjectId`.

| Event | Also appears in |
|---|---|
| upload | A4 UC-1, A7 |
| check | A4 UC-1, A7 |
| process | A7 |
| deIdentify | A7 |

Explore requires AnalysisReady and an approved AccessRequest (`isApproved` in A4 UC-8).

**Implementation note (December 2026):** The built system adds three behaviours that the diagram above does not show. The submitted diagram is left unchanged.

| Transition in the built system | Why |
|---|---|
| `Checked --> Processing : process [prepared]` | UC-5 Prepare is the coordinator's step before processing (screen S-06), so `process` is guarded on a prepared dictionary. |
| `AnalysisReady --> Checked : identifier mark changed / withdraw analysisObjectId` | A copy made with the old identifier marks is withdrawn. Explore, charts and download stop until the dataset is prepared and processed again (PP-5). |
| `AnalysisReady --> Processing : process` and, on failure, `Processing --> AnalysisReady : deIdentify [re-process failed] / keep previous analysisObjectId` | Re-processing is allowed. If it fails, approved researchers keep the last good analysis copy. A first-time failure still ends in ProcessFailed. |

`originObjectId` is still never overwritten.
