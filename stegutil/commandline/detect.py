import typer

app = typer.Typer()


@app.command()
def detect():
    print("detect")
