import { ApiRequestError, apiDownload, isUuid } from "@/lib/api";

/**
 * Download a clinic's data export (ZIP) as an MFA-verified platform admin (ADR-046).
 * The API checks the caller and audits the export; this handler only streams the file through.
 */
export const dynamic = "force-dynamic";

function plain(message: string, status: number): Response {
  return new Response(message, {
    status,
    headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" },
  });
}

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ tenantId: string }> },
): Promise<Response> {
  const { tenantId } = await params;
  if (!isUuid(tenantId)) return plain("Not found.", 404);

  let upstream: Response;
  try {
    upstream = await apiDownload(`/api/v1/platform/tenants/${tenantId}/export`);
  } catch (error) {
    const status = error instanceof ApiRequestError ? error.status : 503;
    return plain(error instanceof ApiRequestError ? error.message : "The export failed.", status);
  }
  if (!upstream.ok || !upstream.body) {
    const payload = await upstream.json().catch(() => null);
    const message = typeof payload?.error?.message === "string"
      ? payload.error.message : "The export could not be created.";
    return plain(message, upstream.status === 200 ? 502 : upstream.status);
  }
  const headers: Record<string, string> = {
    "Content-Type": "application/zip",
    "Content-Disposition":
      upstream.headers.get("content-disposition") ?? 'attachment; filename="engage-export.zip"',
    "Cache-Control": "no-store",
  };
  const length = upstream.headers.get("content-length");
  if (length) headers["Content-Length"] = length;
  return new Response(upstream.body, { status: 200, headers });
}
