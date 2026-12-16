import { dispatch } from "@/lib/api";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

async function handle(request, context) {
  const params = await context.params;
  const path = params.path || [];
  return dispatch(request, path);
}

export const GET = handle;
export const POST = handle;
export const PUT = handle;
export const PATCH = handle;
export const DELETE = handle;
