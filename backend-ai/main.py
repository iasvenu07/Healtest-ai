import io, os, time, base64

from typing import Literal
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from stripe import StripeError
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Font, PatternFill
from sqlalchemy import select
from pydantic import BaseModel, Field
from engine import execute, heal, DEMO, fixture, shop, FLOW

from accounts import db, runs, owner, auth, router, profile, meter

app = FastAPI()
app.middleware("http")(auth)
app.include_router(router)


@app.exception_handler(StripeError)
async def stripe_failure(request, exc):
    return JSONResponse(
        {
            "detail": "Could not confirm billing with Stripe. Please retry or contact the workspace administrator."
        },
        status_code=502,
    )


def scoped():
    return runs.c.owner == owner.get()


class Scenario(BaseModel):
    name: str = Field(min_length=1, max_length=90)
    url: str
    story: str = Field(min_length=1, max_length=4000)


class Failure(BaseModel):
    project_id: str
    url: str
    failed_locator: str
    baseline_fingerprint: dict
    pruned_dom: list[dict]


@app.post("/heal-locator")
def match(f: Failure):
    result = heal(
        str(owner.get()) + ":" + f.project_id,
        f.url,
        f.failed_locator,
        f.baseline_fingerprint,
        f.pruned_dom,
    )
    if not result:
        raise HTTPException(422, "No confident unique match")
    return result


def read(id):
    with db.connect() as c:
        d = c.scalar(select(runs.c.data).where(scoped(), runs.c.id == id))
        if not d:
            raise HTTPException(404, "Run missing")
        return d


def run(data, replay=False):
    meter()
    start = time.time()
    try:
        d = execute(data, replay, str(owner.get()))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, "Browser or model error: " + type(e).__name__)
    d.update(
        generated=not replay,
        date=int(time.time() * 1000),
        duration=round(time.time() - start, 1),
    )
    with db.begin() as c:
        return c.execute(
            runs.insert().values(owner=owner.get(), data=d)
        ).inserted_primary_key[0]


@app.post("/generate-suite")
def generate(s: Scenario):
    return run(s.model_dump())


@app.post("/replay/{id}")
def replay(id: int):
    d = read(id)
    # A failed generation may have stopped before later stages were planned.
    if d["status"] == "Failed" and d["generated"]:
        return run(Scenario.model_validate(d).model_dump())
    for f in d["changes"]:
        if f["state"] == "Approved":
            d["steps"][f["index"]]["base"]["selector"] = f["selector"]
    return run(d, True)


@app.post("/review/{id}/{index}/{state}")
def review(id: int, index: int, state: Literal["Approved", "Rejected"]):
    with db.begin() as c:
        d = c.scalar(
            select(runs.c.data).where(scoped(), runs.c.id == id).with_for_update()
        )
        if not d or not 0 <= index < len(d["changes"]):
            raise HTTPException(404)
        d["changes"][index]["state"] = state
        c.execute(runs.update().where(scoped(), runs.c.id == id).values(data=d))
    return id


@app.get("/runs")
def history():
    with db.connect() as c:
        return dict(
            account=profile(c),
            ai=bool(
                os.getenv("OPENAI_API_KEY") and os.getenv("STAGING_HOSTS", "").strip()
            ),
            demo=DEMO,
            runs=[
                dict(
                    id=i,
                    **{
                        k: v
                        for k, v in d.items()
                        if k not in ("image", "steps", "logs", "story")
                    },
                )
                for i, d in c.execute(
                    select(runs.c.id, runs.c.data)
                    .where(scoped())
                    .order_by(runs.c.id.desc())
                )
            ],
        )


def code(d):
    if d["status"] == "Failed" and d["generated"]:
        return "# Incomplete baseline. Run again to regenerate the full scenario."
    lines = [
        "from playwright.sync_api import expect",
        "",
        "class TestPage:",
        "    def __init__(self, page):",
        "        self.page = page",
    ]
    for i, s in enumerate(d["steps"]):
        locator = next(
            (
                f["selector"]
                for f in d["changes"]
                if f["index"] == i and f["state"] == "Approved"
            ),
            s["base"]["selector"],
        )
        lines.append(f"        self.element_{i} = page.locator({locator!r})")
    lines += ["", "    def scenario(self):"]
    for i, s in enumerate(d["steps"]):
        e = f"self.element_{i}"
        v = repr(s["value"])
        lines.append(
            "        "
            + dict(
                click=e + ".click()",
                fill=e + ".fill(" + v + ")",
                select=e + ".select_option(" + v + ")",
                visible=f"expect({e}).to_be_visible()",
                contains=f"expect({e}).to_contain_text({v})",
            )[s["action"]]
        )
    lines += ["", "def test_scenario(page):"]
    if d["url"] == DEMO and d["story"] == FLOW:
        changed = d["steps"][2]["base"]["selector"] == "#login-submit" or any(
            f["state"] == "Approved" for f in d["changes"]
        )
        lines.extend(
            [
                f"    pages = {shop(changed)!r}",
                "    page.route('**/*', lambda r: r.fulfill(content_type='text/html',body=pages[r.request.url]) if r.request.url in pages else r.abort())",
                f"    page.goto({DEMO!r})",
            ]
        )
    elif d["url"] == DEMO:
        lines.append(
            "    page.set_content("
            + repr(
                fixture(
                    bool(
                        d["changes"]
                        and all(f["state"] == "Approved" for f in d["changes"])
                    )
                    or d["steps"][2]["base"]["selector"] == "#login-submit"
                )
            )
            + ")"
        )
    else:
        lines.append(f"    page.goto({d['url']!r})")
    return "\n".join(lines + ["    TestPage(page).scenario()"])


@app.get("/runs/{id}")
def detail(id: int):
    d = read(id)
    return dict(id=id, **d, code=code(d))


@app.get("/reports/{id}")
def report(id: int):
    d = read(id)
    w = Workbook()
    a = w.active
    a.title = "Summary"
    a.append(["Suite", "Result", "Passed", "Failed", "Healed", "Seconds"])
    a.append(
        [
            d["name"],
            d["status"],
            *[
                sum(l["status"] == x for l in d["logs"])
                for x in ("Passed", "Failed", "Healed")
            ],
            d["duration"],
        ]
    )
    b = w.create_sheet("Step details")
    b.append(
        [
            "Stage",
            "Page",
            "Action",
            "Original selector",
            "Executed selector",
            "Result",
            "Error",
        ]
    )
    for index, l in enumerate(d["logs"]):
        # A page may time out before the next step can be planned.
        original = (
            d["steps"][index]["base"]["selector"] if index < len(d["steps"]) else ""
        )
        b.append(
            [
                l["stage"],
                l["page"],
                l["action"],
                original,
                l["selector"],
                l["status"],
                l.get("error"),
            ]
        )
    for sheet in w:
        sheet.freeze_panes = "A2"
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = min(
                70, max(18, max(len(str(x.value)) for x in col) + 4)
            )
            for cell in col:
                if cell.data_type == "f":
                    cell.data_type = "s"
            col[0].fill = PatternFill("solid", fgColor="14243C")
            col[0].font = Font(color="FFFFFF", bold=True)
    if d["image"]:
        b.add_image(
            Image(io.BytesIO(base64.b64decode(d["image"]))),
            "A" + str(len(d["logs"]) + 4),
        )
    buf = io.BytesIO()
    w.save(buf)
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=healtest-{id}.xlsx"},
    )
