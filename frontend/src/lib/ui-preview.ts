/**
 * UI preview: `NEXT_PUBLIC_UI_PREVIEW=1 bun dev` runs the app without Clerk, so the screens can be
 * clicked through without keys or an account. Only honoured by `next dev`: a production build always
 * requires sign-in, whatever the variable says.
 */
export const uiPreview = process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_UI_PREVIEW === "1";

/**
 * Test session: the real app and backend without Clerk, signed in with the token in TEST_SESSION_TOKEN.
 * `make temp-app` sets it up. The backend still verifies the token. Only honoured by `next dev`, as above.
 */
export const testSession = process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_TEST_SESSION === "1";

/** Clerk is not running: no provider, no redirects for guests, no sign-in screens. */
export const withoutClerk = uiPreview || testSession;
