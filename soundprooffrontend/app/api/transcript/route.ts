// app/api/transcript/route.ts
import { NextResponse } from "next/server";

export const runtime = "nodejs";

export async function POST(req: Request) {
  try {
    const backendBase = process.env.BACKEND_URL;
    if (!backendBase) {
      return NextResponse.json(
        { error: "BACKEND_URL is not set" },
        { status: 500 }
      );
    }

    const formData = await req.formData();

    const upstream = await fetch(`${backendBase}`, {
      method: "POST",
      body: formData,
    });

    const text = await upstream.text();
    return new NextResponse(text, {
      status: upstream.status,
      headers: { "content-type": upstream.headers.get("content-type") ?? "application/json" },
    });
  } catch (e) {
    return NextResponse.json(
      { error: "Failed to proxy transcript request" },
      { status: 500 }
    );
  }
}
