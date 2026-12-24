import { test, expect } from "@playwright/test";
test.use({ channel: "chrome", viewport: { width: 1440, height: 900 } });
test("consent, document, chat, feedback, persistence and responsive shell", async ({
  page,
}) => {
  test.setTimeout(300000);
  page.setDefaultTimeout(45000);
  const root = "http://127.0.0.1:" + (process.env.TWIN_WEB_PORT || 5173);
  const errors: string[] = [];
  const external = new Set<string>();
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (["http:", "https:"].includes(url.protocol) && url.origin !== root)
      external.add(url.origin);
  });
  page.on("pageerror", (e) => errors.push(e.message));
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const link = (name: string) =>
    page.getByRole("link", { name, exact: true }).click();
  const snap = (name: string) =>
    page.screenshot({ path: "../.data/" + name + ".png" });
  await page.goto(root, { timeout: 90000, waitUntil: "domcontentloaded" });
  await page.getByText("Create your twin").waitFor();
  await page.evaluate(() => document.fonts.ready);
  await snap("welcome");
  await button("Create your twin");
  await page.getByLabel("Username").fill("test" + Date.now());
  await page.getByLabel("Password").fill("synthetic-test-pass");
  await button("Create account");
  await page.getByLabel("Twin name").fill("Nova");
  const session = (await page.context().cookies(root + "/api/v1/auth/me")).find(
    (c) => c.name === "twin",
  );
  expect(session?.httpOnly).toBe(true);
  expect(session?.sameSite).toBe("Strict");
  expect(session?.path).toBe("/api/v1");
  await page
    .getByLabel("Goals")
    .fill("Make launch decisions using clear evidence.");
  await page.getByRole("checkbox").check();
  await button("Create twin");
  await page.getByText("Start a conversation").waitFor();
  await snap("overview");
  await link("Knowledge base");
  await page.locator("input[type=file]").setInputFiles({
    name: "facts.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Project Mira launches on April 19."),
  });
  await page.getByText("Preview", { exact: true }).waitFor();
  await page.getByRole("status").filter({ hasText: "Indexed" }).waitFor();
  await button("Reindex");
  await page.getByRole("status").filter({ hasText: "Reindexed" }).waitFor();
  await link("AI chat");
  await page
    .getByLabel("Message", { exact: true })
    .fill("When does Project Mira launch? Cite the source.");
  await button("Send");
  await page.getByLabel("Helpful").waitFor({ timeout: 130000 });
  await expect(page.locator(".assistant")).toContainText("19");
  await snap("chat");
  await button("Helpful");
  await page.getByText("Feedback saved").waitFor();
  await link("Memory explorer");
  await page
    .getByPlaceholder("What should your twin remember?")
    .fill("I prefer compact tables");
  await button("Save memory");
  await page.getByText("I prefer compact tables").waitFor();
  await page.reload();
  await page.getByText("I prefer compact tables").waitFor();
  for (const n of [
    "Personality lab",
    "Decision simulator",
    "Roles",
    "Learning center",
    "Analytics",
    "Settings",
    "Clone studio",
    "Overview",
  ]) {
    await link(n);
    await page.waitForTimeout(300);
    await expect(page.locator("main h2").first()).toBeVisible();
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await snap("mobile");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await button("Menu");
  await page.keyboard.press("Escape");
  await expect(
    page.getByRole("button", { name: "Menu", exact: true }),
  ).toBeFocused();
  const mobile = async (name: string) => {
    await page
      .getByRole("button", { name: "Menu", exact: true })
      .press("Enter");
    await page.getByRole("link", { name, exact: true }).press("Enter");
    await expect(page.locator("header strong")).toHaveText(name);
    await page.waitForTimeout(300);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      name,
    ).toBeLessThanOrEqual(390);
  };
  for (const pageName of [
    "AI chat",
    "Knowledge base",
    "Personality lab",
    "Roles",
    "Learning center",
    "Analytics",
    "Settings",
    "Clone studio",
    "Decision simulator",
  ])
    await mobile(pageName);
  await page.getByLabel("Objective", { exact: true }).fill("Select a pilot");
  await page.getByLabel("Budget ceiling").fill("100");
  await page.getByLabel("Alternative", { exact: true }).nth(0).fill("Over");
  await page.getByLabel("Alternative", { exact: true }).nth(1).fill("Within");
  await page.getByLabel("cost", { exact: true }).first().fill("150");
  await button("Compare & save");
  await expect(page.getByText(/Within leads/)).toBeVisible();
  await page.getByText("Weight sensitivity").click();
  await expect(page.locator("table")).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  const workspace = await (
    await page.request.get(root + "/api/v1/organizations")
  ).json();
  const clones = await (
    await page.request.get(
      root + "/api/v1/organizations/" + workspace[0].id + "/clones",
    )
  ).json();
  for (let i = 0; i < 25; i++) {
    const res = await page.request.post(
      root + "/api/v1/clones/" + clones[0].id + "/memories",
      { data: { text: "Review record " + i } },
    );
    expect(res.ok()).toBeTruthy();
  }
  await mobile("Memory explorer");
  await button("Load more");
  await expect(
    page.getByText("I prefer compact tables", { exact: true }),
  ).toBeVisible();
  await button("Menu");
  await button("Log out");
  await page.getByText("Create your twin").waitFor();
  expect((await page.request.get(root + "/api/v1/auth/me")).status()).toBe(401);
  expect([...external]).toEqual([]);
  expect(errors).toEqual([]);
});
