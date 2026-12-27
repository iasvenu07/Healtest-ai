import hashlib, os, secrets, time
from contextvars import ContextVar
from datetime import datetime, timezone
import stripe
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import (
    create_engine,
    Table,
    Column,
    Integer,
    String,
    MetaData,
    select,
    JSON,
    ForeignKey,
    or_,
)
from sqlalchemy.exc import IntegrityError

db = create_engine(os.getenv("DATABASE_URL", "sqlite:///healtest.db"))
meta = MetaData()
users = Table(
    "customers",
    meta,
    Column("id", Integer, primary_key=True),
    Column("email", String, unique=True, nullable=False),
    Column("password", String, nullable=False),
    Column("customer", String, unique=True),
    Column("status", String, default="free"),
    Column("month", String, default=""),
    Column("used", Integer, default=0),
)
sessions = Table(
    "sessions",
    meta,
    Column("digest", String, primary_key=True),
    Column("owner", ForeignKey("customers.id")),
    Column("expires", Integer),
)
runs = Table(
    "customer_runs",
    meta,
    Column("id", Integer, primary_key=True),
    Column("owner", ForeignKey("customers.id"), index=True, nullable=False),
    Column("data", JSON),
)
meta.create_all(db)
router = APIRouter()
owner = ContextVar("owner")
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
price = os.getenv("STRIPE_PRICE_ID")
secret = os.getenv("STRIPE_WEBHOOK_SECRET")
origin = os.getenv("APP_URL", "").rstrip("/")
enabled = bool(stripe.api_key and price and secret and origin)
limit = int(os.getenv("FREE_MONTHLY_RUNS", "30"))
paid = ("active", "trialing")


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def session(req):
    return digest(
        req.headers.get("authorization", "").removeprefix("Bearer ")
        or req.cookies.get("ht_session", "")
    )


async def auth(req, call):
    path = req.url.path
    if path not in (
        "/auth/register",
        "/auth/login",
        "/billing/webhook",
        "/docs",
        "/openapi.json",
    ):
        with db.connect() as c:
            uid = c.scalar(
                select(sessions.c.owner).where(
                    sessions.c.digest == session(req), sessions.c.expires > time.time()
                )
            )
        if uid is None:
            return JSONResponse({"detail": "Sign in to continue"}, 401)
        owner.set(uid)
    if (
        req.method == "POST"
        and path != "/billing/webhook"
        and req.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"detail": "Cross-site request denied"}, 403)
    res = await call(req)
    res.headers["Cache-Control"] = "private, no-store"
    return res


class Login(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10, max_length=256)
    invite: str = ""


def password(value, salt):
    return (
        salt
        + ":"
        + hashlib.scrypt(
            value.encode(), salt=salt.encode(), n=32768, r=8, p=1, maxmem=67108864
        ).hex()
    )


def issue(c, uid, res):
    raw = secrets.token_urlsafe(32)
    c.execute(sessions.delete().where(sessions.c.expires <= time.time()))
    c.execute(
        sessions.insert().values(
            digest=digest(raw), owner=uid, expires=int(time.time()) + 28800
        )
    )
    res.set_cookie(
        "ht_session",
        raw,
        httponly=True,
        samesite="lax",
        secure=origin.startswith("https://"),
        max_age=28800,
    )
    return {"id": uid}


@router.post("/auth/register")
def register(data: Login, res: Response):
    invite = os.getenv("WORKSPACE_TOKEN")
    if invite and not secrets.compare_digest(invite.encode(), data.invite.encode()):
        raise HTTPException(403, "A valid workspace invitation is required.")
    try:
        with db.begin() as c:
            uid = c.execute(
                users.insert().values(
                    email=data.email.lower(),
                    password=password(data.password, secrets.token_hex(16)),
                )
            ).inserted_primary_key[0]
            return issue(c, uid, res)
    except IntegrityError:
        raise HTTPException(409, "Email already registered.")


@router.post("/auth/login")
def login(data: Login, res: Response):
    with db.begin() as c:
        u = c.execute(select(users).where(users.c.email == data.email.lower())).first()
        check = password(
            data.password, u.password.split(":")[0] if u else secrets.token_hex(16)
        )
        if not u or not secrets.compare_digest(check, u.password):
            raise HTTPException(401, "Incorrect email or password.")
        return issue(c, u.id, res)


@router.post("/auth/logout")
def logout(request: Request, res: Response):
    with db.begin() as c:
        c.execute(sessions.delete().where(sessions.c.digest == session(request)))
    res.delete_cookie("ht_session")
    return {}


def month():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def profile(c):
    u = c.execute(select(users).where(users.c.id == owner.get())).one()
    return dict(
        email=u.email,
        status=u.status,
        pro=u.status in paid,
        billing=enabled,
        used=u.used if u.month == month() else 0,
        limit=limit if enabled and u.status not in paid else None,
        customer=bool(u.customer),
    )


def meter():
    with db.begin() as c:
        mine = users.c.id == owner.get()
        c.execute(
            users.update()
            .where(mine, users.c.month != month())
            .values(month=month(), used=0)
        )
        stmt = users.update().where(mine)
        if enabled:
            stmt = stmt.where(or_(users.c.status.in_(paid), users.c.used < limit))
        if not c.execute(stmt.values(used=users.c.used + 1)).rowcount:
            raise HTTPException(
                402,
                "Monthly run allowance reached. Manage your subscription in Settings.",
            )


def sync_customer(c, customer):
    subs = stripe.Subscription.list(customer=customer, status="all", limit=100)
    statuses = [
        s["status"]
        for s in subs["data"]
        if any(i["price"]["id"] == price for i in s["items"]["data"])
    ]
    # Prefer existing subscriptions over canceled history, even if a later
    # checkout expired. Customers in recovery should go to the portal.
    status = next(
        (
            state
            for state in (*paid, "past_due", "unpaid", "incomplete", "paused")
            if state in statuses
        ),
        statuses[0] if statuses else "free",
    )
    c.execute(users.update().where(users.c.customer == customer).values(status=status))
    return status


@router.post("/billing/refresh")
def refresh_plan():
    # Always use the signed-in account's stored Stripe ID. Never accept a
    # customer identifier, price or plan from the browser's return URL.
    with db.begin() as c:
        customer = c.scalar(
            select(users.c.customer).where(users.c.id == owner.get()).with_for_update()
        )
        if enabled and customer:
            sync_customer(c, customer)
        return profile(c)


@router.post("/billing/session/{action}")
def billing(action: str):
    if not enabled:
        raise HTTPException(503, "Stripe is not configured.")
    with db.begin() as c:
        u = c.execute(
            select(users).where(users.c.id == owner.get()).with_for_update()
        ).one()
        customer = u.customer
        if action == "portal" and customer:
            return {
                "url": stripe.billing_portal.Session.create(
                    customer=customer, return_url=origin
                ).url
            }
        if action != "checkout":
            raise HTTPException(400, "Invalid billing action")
        if not customer:
            customer = stripe.Customer.create(
                email=u.email, idempotency_key="healtest-" + digest(u.email + str(u.id))
            ).id
            c.execute(
                users.update().where(users.c.id == u.id).values(customer=customer)
            )
        if sync_customer(c, customer) in (
            *paid,
            "past_due",
            "unpaid",
            "incomplete",
            "paused",
        ):
            return {
                "url": stripe.billing_portal.Session.create(
                    customer=customer, return_url=origin
                ).url
            }
        checkout = stripe.checkout.Session.create(
            mode="subscription",
            customer=customer,
            line_items=[dict(price=price, quantity=1)],
            success_url=origin + "/?billing=return",
            cancel_url=origin + "/?billing=cancel",
            idempotency_key=f"checkout-{customer}-{int(time.time())//600}",
        )
        return {"url": checkout.url}


@router.post("/billing/webhook")
async def events(request: Request):
    if not enabled:
        raise HTTPException(503)
    try:
        event = stripe.Webhook.construct_event(
            await request.body(), request.headers.get("stripe-signature", ""), secret
        )
    except (ValueError, stripe.SignatureVerificationError):
        raise HTTPException(400, "Invalid webhook signature")
    if (
        event["type"].startswith("customer.subscription.")
        or event["type"] == "checkout.session.completed"
    ):
        customer = event["data"]["object"]["customer"]
        from starlette.concurrency import run_in_threadpool

        await run_in_threadpool(refresh, customer)
    return {"received": True}


def refresh(customer):
    with db.begin() as c:
        if c.scalar(
            select(users.c.id).where(users.c.customer == customer).with_for_update()
        ):
            sync_customer(c, customer)
