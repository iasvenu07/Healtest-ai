import os, unittest, io

os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite:///test.db")
from playwright.sync_api import sync_playwright
from main import app
from engine import DEMO, heal, FLOW
from fastapi.testclient import TestClient
from openpyxl import load_workbook


class TestDemo(unittest.TestCase):
    def test_single(self):
        self.flow("invalid password")

    def test_pages(self):
        self.flow(FLOW)

    def flow(self, story):
        c = customer()
        a = c.post(
            "/generate-suite",
            json=dict(name="Demo", url=DEMO, story=story),
        ).json()
        self.assertEqual(c.get(f"/runs/{a}").json()["status"], "Passed")
        b = c.post(f"/replay/{a}").json()
        self.assertEqual(c.get(f"/runs/{b}").json()["status"], "Healed")
        other = customer()
        self.assertEqual(len(c.get("/runs").json()["runs"]), 2)
        self.assertEqual(other.get("/runs").json()["runs"], [])
        for path in ["runs", "reports"]:
            self.assertEqual(other.get(f"/{path}/{b}").status_code, 404)
        self.assertEqual(other.post(f"/review/{b}/0/Approved").status_code, 404)
        self.assertEqual(other.post(f"/replay/{b}").status_code, 404)
        if story == FLOW:
            self.assertEqual(
                len(set(l["page"] for l in c.get(f"/runs/{b}").json()["logs"])), 4
            )
        w = load_workbook(io.BytesIO(c.get(f"/reports/{b}").content))
        self.assertEqual(w["Summary"]["E2"].value, 1)
        c.post(f"/review/{b}/0/Approved")
        d = c.post(f"/replay/{b}").json()
        self.assertEqual(c.get(f"/runs/{d}").json()["status"], "Passed")
        script = c.get(f"/runs/{d}").json()["code"]
        namespace = {}
        exec(compile(script, "export", "exec"), namespace)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
            )
            namespace["test_scenario"](browser.new_page())
            browser.close()

    def test_ambiguous(self):
        f = dict(tag="button", text="Submit")
        self.assertIsNone(
            heal(
                "p",
                DEMO,
                "#old",
                f,
                [dict(**f, selector="#a"), dict(**f, selector="#b")],
            )
        )


import secrets, json, time, hmac, hashlib
import accounts
from unittest.mock import patch
from types import SimpleNamespace


def customer():
    c = TestClient(app)
    data = {"email": secrets.token_hex(6) + "@example.org", "password": "test-password"}
    assert c.post("/auth/register", json=data).status_code == 200
    assert c.post("/auth/logout").status_code == 200
    assert c.get("/runs").status_code == 401
    assert c.post("/auth/login", json=data).status_code == 200
    return c


class Billing(unittest.TestCase):
    def test_billing(self):
        c = customer()
        other = customer()
        self.assertEqual(len(c.get("/runs").json()["runs"]), 0)
        self.assertEqual(other.get("/runs").json()["runs"], [])
        cid = "cus_" + secrets.token_hex(8)
        with patch.multiple(
            accounts, enabled=True, limit=0, secret="whsec_test", price="price_test"
        ), patch.object(
            accounts.stripe.Customer, "create", return_value=SimpleNamespace(id=cid)
        ), patch.object(
            accounts.stripe.Subscription, "list", return_value={"data": []}
        ) as subs, patch.object(
            accounts.stripe.checkout.Session,
            "create",
            return_value=SimpleNamespace(url="https://checkout.stripe.com/test"),
        ), patch.object(
            accounts.stripe.billing_portal.Session,
            "create",
            return_value=SimpleNamespace(url="https://billing.stripe.com/test"),
        ):
            self.assertEqual(
                c.post(
                    "/generate-suite", json=dict(name="demo", url=DEMO, story="demo")
                ).status_code,
                402,
            )
            self.assertEqual(c.post("/billing/session/checkout").status_code, 200)
            subs.return_value = {
                "data": [
                    {
                        "items": {"data": [{"price": {"id": "price_test"}}]},
                        "status": "trialing",
                    }
                ]
            }
            self.assertTrue(c.post("/billing/refresh").json()["pro"])
            subs.assert_called_with(customer=cid, status="all", limit=100)
            subs.reset_mock()
            self.assertFalse(
                other.post("/billing/refresh", json={"customer": cid}).json()["pro"]
            )
            subs.assert_not_called()
            self.assertEqual(TestClient(app).post("/billing/refresh").status_code, 401)
            with patch.object(
                accounts.stripe.Subscription,
                "list",
                side_effect=accounts.stripe.StripeError("provider failure"),
            ):
                failure = c.post("/billing/refresh")
                self.assertEqual(failure.status_code, 502)
                self.assertNotIn("provider failure", failure.text)
                self.assertTrue(c.get("/runs").json()["account"]["pro"])
            subs.return_value = {"data": []}
            self.assertFalse(c.post("/billing/refresh").json()["pro"])
            payload = json.dumps(
                {
                    "id": "evt_test",
                    "object": "event",
                    "type": "customer.subscription.updated",
                    "data": {"object": {"customer": cid}},
                }
            )
            t = int(time.time())
            signature = hmac.new(
                b"whsec_test", f"{t}.{payload}".encode(), hashlib.sha256
            ).hexdigest()
            self.assertEqual(
                c.post("/billing/webhook", content=payload).status_code, 400
            )
            for status in ["active", "active", "canceled"]:
                subs.return_value = {
                    "data": [
                        {
                            "items": {"data": [{"price": {"id": "price_test"}}]},
                            "status": status,
                        }
                    ]
                }
                self.assertEqual(
                    c.post(
                        "/billing/webhook",
                        content=payload,
                        headers={"Stripe-Signature": f"t={t},v1={signature}"},
                    ).status_code,
                    200,
                )
                self.assertEqual(
                    c.get("/runs").json()["account"]["pro"], status == "active"
                )
                self.assertFalse(other.get("/runs").json()["account"]["pro"])
            self.assertEqual(c.post("/billing/session/portal").status_code, 200)


class Regression(unittest.TestCase):
    def test_missing_navigation_is_reported_and_can_be_retried(self):
        from engine import shop

        c = customer()
        broken = shop(False)
        # The first field changes the page but Sign in never opens the catalog.
        broken[DEMO] = (
            broken[DEMO]
            .replace(
                '<input id="email"',
                """<input oninput="document.querySelector('h3').innerText='Ready'" id="email" """,
            )
            .replace("(location.href='/catalog')", "''")
        )
        with patch("engine.shop", return_value=broken):
            response = c.post(
                "/generate-suite", json=dict(name="Stuck", url=DEMO, story=FLOW)
            )
        self.assertEqual(response.status_code, 200)
        run_id = response.json()
        result = c.get(f"/runs/{run_id}").json()
        self.assertEqual(result["status"], "Failed")
        self.assertEqual(result["logs"][-1]["stage"], 2)
        self.assertEqual(result["logs"][-1]["action"], "wait for page")
        self.assertIn("Incomplete baseline", result["code"])
        workbook = load_workbook(io.BytesIO(c.get(f"/reports/{run_id}").content))
        self.assertEqual(workbook["Step details"]["F5"].value, "Failed")
        self.assertIn("Stage 2", workbook["Step details"]["G5"].value)
        retry = c.post(f"/replay/{run_id}").json()
        self.assertEqual(c.get(f"/runs/{retry}").json()["status"], "Passed")

    def test_interrupted_baseline_and_screenshot(self):
        from engine import shop

        c = customer()
        broken = shop(False)
        broken[DEMO] = broken[DEMO].replace("<button", "<button disabled")
        with patch("engine.shop", return_value=broken):
            a = c.post(
                "/generate-suite", json=dict(name="=demo", url=DEMO, story=FLOW)
            ).json()
        result = c.get(f"/runs/{a}").json()
        self.assertEqual(result["status"], "Failed")
        self.assertTrue(result["image"])
        workbook = load_workbook(io.BytesIO(c.get(f"/reports/{a}").content))
        self.assertEqual(workbook["Summary"]["A2"].data_type, "s")
        self.assertEqual(len(workbook["Step details"]._images), 1)
        b = c.post(f"/replay/{a}").json()
        result = c.get(f"/runs/{b}").json()
        self.assertEqual(result["status"], "Passed")
        self.assertEqual(result["logs"][-1]["stage"], 4)
        self.assertEqual(result["logs"][-1]["action"], "contains")

    def test_api_and_cache_outage(self):
        import redis

        c = customer()
        token = c.cookies.get("ht_session")
        client = TestClient(app, headers={"Authorization": "Bearer " + token})
        old = {"tag": "button", "text": "Buy", "selector": "#old"}
        payload = dict(
            project_id="shop",
            url=DEMO,
            failed_locator="#old",
            baseline_fingerprint=old,
            pruned_dom=[dict(old, selector="#new")],
        )
        with patch("engine.cache") as cache:
            cache.get.side_effect = cache.setex.side_effect = redis.ConnectionError()
            self.assertEqual(
                client.post("/heal-locator", json=payload).json()["selector"], "#new"
            )
        payload["pruned_dom"].append(dict(old, selector="#second"))
        self.assertEqual(client.post("/heal-locator", json=payload).status_code, 422)
        c.post("/auth/logout")
        self.assertEqual(client.get("/runs").status_code, 401)

    def test_staging_guard_and_invitation(self):
        c = customer()
        with patch.dict(
            os.environ,
            {"STAGING_HOSTS": "example.invalid", "WORKSPACE_TOKEN": "invite"},
        ):
            self.assertEqual(
                c.post(
                    "/generate-suite",
                    json=dict(
                        name="Blocked", url="https://outside.invalid", story="Click"
                    ),
                ).status_code,
                400,
            )
            self.assertEqual(
                c.post(
                    "/auth/register",
                    json=dict(email="other@example.invalid", password="test-password"),
                ).status_code,
                403,
            )


class ModelContract(unittest.TestCase):
    def test_structured_generation_and_healing(self):
        import httpx2 as httpx
        from engine import plan

        live = [{"tag": "button", "text": "Continue", "selector": "#next"}]
        replies = [
            {"steps": [{"index": 0, "action": "click", "value": ""}]},
            {"steps": [{"index": 0, "action": "visible", "value": ""}]},
            {"index": 0, "confidence": 0.85},
        ]

        def respond(client, request, **kwargs):
            body = json.loads(request.content)
            self.assertEqual(body["response_format"]["type"], "json_schema")
            return httpx.Response(
                200,
                request=request,
                json={
                    "id": "chatcmpl-test",
                    "object": "chat.completion",
                    "created": 1,
                    "model": "gpt-4o-mini",
                    "choices": [
                        {
                            "index": 0,
                            "finish_reason": "stop",
                            "message": {
                                "role": "assistant",
                                "content": json.dumps(replies.pop(0)),
                            },
                        }
                    ],
                },
            )

        with patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "fake",
                "OPENAI_BASE_URL": "https://mock.invalid/v1",
                "LANGCHAIN_TRACING_V2": "false",
                "LANGSMITH_TRACING": "false",
            },
        ), patch.object(httpx.Client, "send", respond), patch("engine.cache", None):
            self.assertEqual(
                plan("Click Continue", live, False, False).steps[0].action, "click"
            )
            self.assertEqual(
                plan("Verify Continue", live, False).steps[0].action, "visible"
            )
            self.assertEqual(
                heal("test", "https://example.invalid", "#old", live[0], live)[
                    "confidence"
                ],
                0.85,
            )
            self.assertFalse(replies)


@unittest.skipUnless(os.getenv("REDIS_URL"), "Requires Redis")
class RedisIntegration(unittest.TestCase):
    def test_cached_heal(self):
        from engine import cache

        project = secrets.token_hex(10)
        live = [dict(tag="button", selector="#new", text="Save")]
        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock"}), patch(
            "engine.review_match",
            return_value=SimpleNamespace(index=0, confidence=0.88),
        ) as rank:
            for _ in range(2):
                self.assertEqual(
                    heal(project, "https://mock.invalid", "#old", live[0], live)[
                        "selector"
                    ],
                    "#new",
                )
            self.assertEqual(rank.call_count, 1)
            self.assertTrue(cache.ping())


def tearDownModule():
    from engine import cache

    if cache is not None:
        cache.close()
    accounts.db.dispose()
