# Connected synthetic demo walkthrough

Run from `frontend/`.

```sh
npm run dev:demo
```

Open the local Vite URL with `/?scenario=clean` to start with no research projects or coordinator contributions. The institutional sample catalogue is available as a starting point. The default URL also offers preconfigured sample projects for exercising existing analysis and review screens.

1. Sign in as the demo coordinator. Open **Upload** and use **Browse files** or drag and drop a synthetic CSV. The [invalid sample](../../frontend/tests/fixtures/kisumu-missing-date.csv) omits `visit_date`. Choose **Kisumu baseline example**, confirm synthetic data, run **Check selected file**, then upload. Review the failed report and disabled preparation.
2. Submit the [valid sample](../../frontend/tests/fixtures/kisumu-demo.csv) as a new upload. Give it a recognizable title, choose the Kisumu profile, and confirm synthetic data. For the fixture's LDL entry, enter the documented definition “Lower than detectable limit.” Prepare the dataset and review its analysis object and activity.
3. Use the account menu to **Switch to researcher**. Search **Discover datasets** for the title you entered and open the permitted metadata. Choose **Request access**, create or select a project, and enter a purpose and expected benefit. Review the submitted request. The project cannot open the dataset for analysis while approval is pending.
4. Switch to custodian, find the exact request in **Review queue**, and decide. To exercise denial, submit a separate request from another project and enter a denial reason when reviewing it.
5. Switch back to researcher. Open **Notifications**, then the approved project and dataset. Explore its prepared data, apply a filter, build a chart, and open **Governed download**. The simulation shows the prepared record count and adds a scoped download activity entry. A second project needs its own decision.
6. Use **Reset demo** in the account menu to clear the session and return to the clean scenario. Persona switching preserves in-memory state. Reloading or leaving the application discards it.

Use only synthetic data. General CSV accepts unrelated study shapes and prepares a synthetic row-completeness summary. The Kisumu profile uses a bounded set of documented demo fields. The demo issues no real files, storage or audit receipts.
