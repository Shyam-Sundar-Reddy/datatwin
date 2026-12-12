import typer

from datatwin import __version__

app = typer.Typer(
    name="datatwin",
    help="Schema-driven comparison of huge datasets, no cluster required.",
)


@app.command()
def version() -> None:
    """Print the datatwin version."""
    typer.echo(__version__)


@app.command()
def compare() -> None:
    """Compare two datasets (not implemented yet)."""
    typer.echo("datatwin compare: not implemented yet, see DATA_COMPARE_SCOPE.md")


if __name__ == "__main__":
    app()
