import { ActionButton, ActionForm } from "@/components/ActionForm";
import { Badge, Field, formatDate } from "@/components/ui";
import { ApiRequestError, apiGet } from "@/lib/api";
import { changeSubscription, closeClinic, createClinic, deleteClinicNow, setClinicStatus } from "@/lib/actions";
import type { Catalogue, PlatformOverview, Subscription } from "@/lib/types";

const STATUSES = [
  { key: "trialing", label: "Trial" },
  { key: "active", label: "Active" },
  { key: "past_due", label: "Payment overdue" },
  { key: "cancelled", label: "Cancelled" },
];

export default async function PlatformClinicsPage() {
  let subscriptions: Subscription[];
  let catalogue: Catalogue;
  let overview: PlatformOverview;
  try {
    [subscriptions, catalogue, overview] = await Promise.all([
      apiGet<Subscription[]>("/api/v1/platform/subscriptions"),
      apiGet<Catalogue>("/api/v1/platform/plans"),
      apiGet<PlatformOverview>("/api/v1/platform/analytics"),
    ]);
  } catch (error) {
    if (error instanceof ApiRequestError && error.status === 403) {
      return <p className="notice-inline">Platform tools need an MFA-verified platform administrator.</p>;
    }
    throw error;
  }
  const planName = new Map(catalogue.plans.map((p) => [p.key, p.name]));

  return (
    <>
      <h1>Clinics &amp; plans</h1>
      <section className="panel" aria-label="This month">
        <h2>This month</h2>
        <div className="stats">
          <div><strong>{overview.paying_clinics}</strong><span>paying clinics</span></div>
          <div>
            <strong>₦{overview.estimated_monthly_revenue_ngn.toLocaleString("en-GB")}</strong>
            <span>estimated monthly revenue</span>
          </div>
          <div><strong>${overview.ai_cost_usd_this_month.toFixed(2)}</strong><span>AI cost so far</span></div>
        </div>
        <table className="table">
          <thead><tr><th scope="col">Clinic</th><th scope="col">Plan</th><th scope="col">Messages</th>
            <th scope="col">Bookings</th><th scope="col">Emails</th><th scope="col">AI $</th></tr></thead>
          <tbody>
            {overview.clinics.map((c) => (
              <tr key={c.tenant_id}>
                <td>{c.display_name}</td>
                <td>{c.plan_name} · {c.subscription_status}</td>
                <td>{c.messages.toLocaleString("en-GB")} / {(c.limits.messages_month ?? 0).toLocaleString("en-GB")}</td>
                <td>{c.bookings} / {c.limits.bookings_month ?? "—"}</td>
                <td>{c.emails} / {c.limits.emails_month ?? "—"}</td>
                <td>{c.ai_usd.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="panel" aria-label="Create a clinic">
        <h2>Create a clinic</h2>
        <p className="hint">
          The owner receives an invitation email to set a password. New clinics start as
          &quot;pending&quot;: their website chat works once you activate them below.
        </p>
        <ActionForm action={createClinic} submitLabel="Create clinic">
          <div className="form-grid">
            <Field label="Clinic name (shown to patients)">
              <input name="display_name" required minLength={2} maxLength={120} placeholder="e.g. Lumen Eye Clinic" />
            </Field>
            <Field label="Registered business name (optional)">
              <input name="legal_name" maxLength={200} placeholder="e.g. Lumen Eye Clinic Ltd" />
            </Field>
            <Field label="Owner's email">
              <input name="owner_email" type="email" required maxLength={254} autoComplete="off" />
            </Field>
            <Field label="Starting plan">
              <select name="plan_key" defaultValue="essentials">
                {catalogue.plans.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
              </select>
            </Field>
          </div>
        </ActionForm>
      </section>
      <p>
        Assign each clinic&apos;s plan. Changing a plan never changes the clinic&apos;s data, website
        chat or widget key. No payment is taken here; prices are for your records.
      </p>
      {subscriptions.map((s) => (
        <section key={s.tenant_id} className="panel" aria-label={s.display_name}>
          <div className="row-between">
            <h2>{s.display_name}</h2>
            <span>
              <Badge tone={s.status === "active" ? "good" : s.status === "cancelled" ? "bad" : "warn"}>
                {planName.get(s.plan_key) ?? s.plan_key} · {STATUSES.find((x) => x.key === s.status)?.label}
              </Badge>
              {" "}
              {s.tenant_status === "active"
                ? <Badge tone="good">Clinic active</Badge>
                : <Badge tone="bad">Clinic {s.tenant_status}</Badge>}
            </span>
          </div>
          {s.current_period_end && <p className="muted small">Period ends {formatDate(s.current_period_end)}</p>}
          <div className="button-row">
            {s.tenant_status !== "active" && s.tenant_status !== "closed" && (
              <ActionButton action={setClinicStatus.bind(null, s.tenant_id, "reactivate")}
                            submitLabel={s.tenant_status === "pending" ? "Activate clinic" : "Reactivate clinic"} />
            )}
            {s.tenant_status === "active" && (
              <ActionButton action={setClinicStatus.bind(null, s.tenant_id, "suspend")}
                            submitLabel="Suspend clinic" tone="danger"
                            confirmText={`Suspend ${s.display_name}? Its staff lose access and its website chat stops until you reactivate it.`} />
            )}
          </div>
          <details className="panel-section">
            <summary>Data export and closing</summary>
            <p>
              <a href={`/platform/clinics/${s.tenant_id}/export`} download>Download data export (ZIP)</a>
              {" "}— everything this clinic holds, including patient conversations and uploaded
              documents. Store it securely and delete it when no longer needed.
            </p>
            {s.tenant_status === "closed" ? (
              <>
                <p>
                  <strong>Closed.</strong> Its data and files will be deleted on{" "}
                  {s.delete_after ? formatDate(s.delete_after) : "the scheduled date"}.
                </p>
                <ActionForm action={deleteClinicNow.bind(null, s.tenant_id)} submitLabel="Delete now"
                  tone="danger" confirmText={`Delete ${s.display_name} and all its files within the hour? This cannot be undone.`}>
                  <Field label={`Type the clinic's name to confirm: ${s.display_name}`}>
                    <input name="confirm_name" required maxLength={120} autoComplete="off" />
                  </Field>
                </ActionForm>
              </>
            ) : (
              <ActionForm action={closeClinic.bind(null, s.tenant_id)} submitLabel="Close clinic for good"
                tone="danger" confirmText={`Close ${s.display_name}? Staff lose access and the chat stops at once. This cannot be undone.`}>
                <p className="hint">
                  Closing stops staff access and the website chat immediately and cannot be undone.
                  The data is kept for 30 days so you can still export it, then deleted with all
                  uploaded files.
                </p>
                <Field label={`Type the clinic's name to confirm: ${s.display_name}`}>
                  <input name="confirm_name" required maxLength={120} autoComplete="off" />
                </Field>
              </ActionForm>
            )}
          </details>
          <ActionForm action={changeSubscription.bind(null, s.tenant_id)} submitLabel="Save subscription">
            <div className="form-grid">
              <Field label="Plan">
                <select name="plan_key" defaultValue={s.plan_key}>
                  {catalogue.plans.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
                </select>
              </Field>
              <Field label="Status">
                <select name="status" defaultValue={s.status}>
                  {STATUSES.map((x) => <option key={x.key} value={x.key}>{x.label}</option>)}
                </select>
              </Field>
              <Field label="Period end (optional)">
                <input type="date" name="current_period_end"
                  defaultValue={s.current_period_end ? s.current_period_end.slice(0, 10) : ""} />
              </Field>
              <Field label="Agreed monthly price, ₦ (optional)">
                <input type="number" min={0} name="monthly_price_override_ngn"
                  defaultValue={s.monthly_price_override_ngn ?? ""} />
              </Field>
            </div>
            <Field label="Notes (optional)">
              <input name="notes" maxLength={500} defaultValue={s.notes ?? ""} />
            </Field>
          </ActionForm>
        </section>
      ))}
    </>
  );
}
