import { NextResponse } from "next/server";

type SessionPayload = {
  token: string;
};

function isSessionPayload(value: unknown): value is SessionPayload {
  return (
    typeof value === "object" &&
    value !== null &&
    "token" in value &&
    typeof value.token === "string" &&
    /^\d+\.\d+\.[a-f0-9]{64}$/.test(value.token)
  );
}

export async function POST(request: Request) {
  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid session payload." }, { status: 400 });
  }

  if (!isSessionPayload(payload)) {
    return NextResponse.json({ error: "Invalid session payload." }, { status: 400 });
  }

  const expiresAt = Number(payload.token.split(".")[1]);
  const maxAge = expiresAt - Math.floor(Date.now() / 1000);
  if (!Number.isSafeInteger(expiresAt) || maxAge <= 0) {
    return NextResponse.json({ error: "Session has expired." }, { status: 400 });
  }

  const response = NextResponse.json({ saved: true });
  response.cookies.set("strava_user_session", payload.token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge,
  });
  return response;
}
