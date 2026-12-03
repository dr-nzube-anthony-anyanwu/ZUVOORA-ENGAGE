import Link from "next/link";
import { ActionButton, ActionForm } from "@/components/ActionForm";
import { Badge, Field, ReadOnlyNotice } from "@/components/ui";
import {
  removeWidgetLogo, resetWidgetLook, rotateWidgetKey, saveWidgetGreeting, saveWidgetLook, setWidgetEnabled,
  uploadWidgetLogo,
} from "@/lib/actions";
import { load, loadClinic } from "@/lib/clinic";
import { canEdit, type WidgetSettings } from "@/lib/types";

/** Public base URL of the Engage API that serves the widget (server-side setting). */
const PUBLIC_API_URL = (process.env.ENGAGE_PUBLIC_API_URL ?? "http://127.0.0.1:8073").replace(/\/$/, "");

export default async function WidgetPage({ params }: { params: Promise<{ tenantId: string }> }) {
  const { tenantId } = await params;
  const clinic = await loadClinic(tenantId);
  const widget = await load<WidgetSettings>(tenantId, "widget");
  const editable = canEdit(clinic.my_role);
  const brand = widget.brand_color ?? "#0b2258";
  const onBrand = widget.on_brand ?? "#ffffff";
  const label = widget.launcher_label ?? "Chat with us";
  const snippet =
    `<script src="${PUBLIC_API_URL}/widget/v1/loader.js" data-engage-key="${widget.public_key}" async></script>`;

  return (
    <>
      <h1>Chat widget</h1>
      <p>
        The chat answers patients from your <strong>published</strong> information only. It only
        appears on your verified website domains.
      </p>
      <section className="panel">
        <div className="row-between">
          <h2>Status</h2>
          {widget.enabled ? <Badge tone="good">On</Badge> : <Badge>Off</Badge>}
        </div>
        {widget.verified_hosts.length === 0 ? (
          <p className="notice-inline">
            No verified domain yet. <Link href={`/clinics/${tenantId}/domains`}>Verify your website</Link>{" "}
            before turning the chat on.
          </p>
        ) : (
          <p>Works on: {widget.verified_hosts.map((h) => <code key={h} className="mono">{h} </code>)}</p>
        )}
        {editable && (
          <div className="actions-row">
            {widget.enabled ? (
              <ActionButton action={setWidgetEnabled.bind(null, tenantId, false)} submitLabel="Turn chat off"
                            tone="secondary" confirmText="Turn the chat off on your website?" />
            ) : (
              <ActionButton action={setWidgetEnabled.bind(null, tenantId, true)} submitLabel="Turn chat on" />
            )}
          </div>
        )}
      </section>
      <section className="panel">
        <h2>Add it to your website</h2>
        <p>Paste this snippet just before the closing <code>&lt;/body&gt;</code> tag on your site.</p>
        <pre className="text-preview mono copyable" aria-label="Embed snippet">{snippet}</pre>
        {editable && (
          <div className="actions-row">
            <ActionButton action={rotateWidgetKey.bind(null, tenantId)} submitLabel="Replace key" tone="danger"
                          confirmText="Create a new key? The current snippet stops working until you update your website." />
          </div>
        )}
      </section>
      <section className="panel" aria-labelledby="look-heading">
        <h2 id="look-heading">Look and feel</h2>
        <p>
          Your logo, brand colour and button text appear in the chat on your website. Changes reach
          your website within 5 minutes.
        </p>
        <div className="widget-preview" aria-label="Preview of your chat">
          <div className="widget-preview-head" style={{ background: brand, color: onBrand }}>
            {widget.logo && (
              // A small data: URI that the API already re-encoded; next/image cannot optimise it.
              // eslint-disable-next-line @next/next/no-img-element
              <img src={widget.logo} alt="" width={32} height={32} className="widget-preview-logo" />
            )}
            <strong>{clinic.tenant.display_name}</strong>
          </div>
          <div className="widget-preview-body">
            <p className="widget-preview-msg">{widget.greeting}</p>
            <p className="widget-preview-msg visitor" style={{ background: brand, color: onBrand }}>
              Do you have appointments on Saturday?
            </p>
          </div>
          <span className="widget-preview-button" style={{ background: brand, color: onBrand }}>{label}</span>
        </div>
        {!editable && <ReadOnlyNotice />}
        {editable && (
          <>
            <ActionForm action={saveWidgetLook.bind(null, tenantId)} submitLabel="Save colour and button text">
              <div className="form-grid">
                <Field label="Brand colour"
                  hint="Used for the chat button, the chat header and the patient's messages. Colours that would make text hard to read are refused, with a readable shade suggested.">
                  <input type="color" name="brand_color" defaultValue={brand} />
                </Field>
                <Field label="Chat button text" hint={'For example "Chat with us" or "Book or ask". Up to 40 characters.'}>
                  <input name="launcher_label" maxLength={40} defaultValue={widget.launcher_label ?? ""}
                    placeholder="Chat with us" />
                </Field>
              </div>
            </ActionForm>
            <ActionForm action={uploadWidgetLogo.bind(null, tenantId)} submitLabel="Upload logo">
              <Field label="Logo"
                hint="PNG, JPG or WebP, up to 2 MB. A square or wide logo works best. It is checked for viruses and resized; SVG files are not accepted.">
                <input type="file" name="logo" accept="image/png,image/jpeg,image/webp" required />
              </Field>
            </ActionForm>
            <div className="actions-row">
              {widget.logo && (
                <ActionButton action={removeWidgetLogo.bind(null, tenantId)} submitLabel="Remove logo"
                              tone="secondary" confirmText="Remove the logo from your chat?" />
              )}
              {(widget.brand_color || widget.launcher_label) && (
                <ActionButton action={resetWidgetLook.bind(null, tenantId)} submitLabel="Use the standard colours"
                              tone="secondary" />
              )}
            </div>
          </>
        )}
      </section>
      <section className="panel">
        <h2>Greeting</h2>
        {!editable && <ReadOnlyNotice />}
        <ActionForm action={saveWidgetGreeting.bind(null, tenantId)} submitLabel="Save greeting">
          <fieldset disabled={!editable}>
            <Field label="First message patients see" hint="Plain text, up to 300 characters.">
              <textarea name="greeting" rows={3} maxLength={300} required defaultValue={widget.greeting} />
            </Field>
          </fieldset>
        </ActionForm>
      </section>
    </>
  );
}
