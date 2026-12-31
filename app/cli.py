"""Terminal commands: `flask create-admin` and `flask load-demo`."""

import click
import pandas as pd
from flask.cli import with_appcontext

from app.config import BASE_DIR
from app.models import Officer, db
from app.services.inference import ModelUnavailable, get_predictor
from app.services.pipeline import run_analysis

MIN_PASSWORD_LENGTH = 6
DEMO_COMMENTS = BASE_DIR / "data" / "raw" / "comments.csv"
DEMO_BATCHES = {
    "officer.north": ["2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03"],
    "officer.south": ["2025-09", "2025-10", "2026-04"],
}
DEMO_BATCH_SIZE = 60


@click.command("create-admin")
@click.option("--id", "officer_id", prompt="Admin ID", default="admin", show_default=True)
@click.password_option()
@with_appcontext
def create_admin(officer_id, password):
    """Create an administrator account."""
    _add_account(officer_id, password, "admin")
    db.session.commit()
    click.echo(f'Admin "{officer_id}" created.')


@click.command("load-demo")
@click.password_option(help="Password for the demo officers.")
@with_appcontext
def load_demo(password):
    """Add two demo officers with analyses of the published comments. Needs the ABSA model."""
    if Officer.query.filter(Officer.officer_id.in_(DEMO_BATCHES)).first():
        click.echo("The demo data is already loaded.")
        return
    try:
        get_predictor()
    except ModelUnavailable as error:
        raise click.ClickException(str(error)) from error
    by_month = pd.read_csv(DEMO_COMMENTS).dropna().groupby("month")
    for number, (officer_id, months) in enumerate(DEMO_BATCHES.items()):
        officer = _add_account(officer_id, password, "officer")
        for month in months:
            group = by_month.get_group(month)
            sample = group.sample(min(DEMO_BATCH_SIZE, len(group)), random_state=number)
            comments = [{"text": text, "video_url": None, "date": month} for text in sample["comment"]]
            run_analysis(f"TikTok comments {month}", comments, officer, with_report=False)
        click.echo(f'Officer "{officer_id}" added with {len(months)} analyses.')


def _add_account(officer_id, password, role):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise click.ClickException(f"The password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if Officer.query.filter_by(officer_id=officer_id).first():
        raise click.ClickException(f'"{officer_id}" already exists.')
    account = Officer(officer_id=officer_id, role=role)
    account.set_password(password)
    db.session.add(account)
    db.session.flush()
    return account
