from flask import Flask, render_template, request, redirect, url_for
import requests
import os

app = Flask(__name__)
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

@app.route("/")
def index():
    try:
        response = requests.get(f"{BACKEND_URL}/api/zbiorki", timeout=5)
        data = response.json()
    except Exception as e:
        data = {"status_bazy": f"Błąd połączenia z backendem: {str(e)}", "zbiorki": []}
    return render_template("index.html", data=data)


@app.route("/nowa", methods=["GET", "POST"])
def nowa_zbiorka():
    error = None
    if request.method == "POST":
        cel = request.form.get("cel", "").strip()
        try:
            zebrano = float(request.form.get("zebrano", 0) or 0)
            res = requests.post(
                f"{BACKEND_URL}/api/zbiorki",
                json={"cel": cel, "zebrano": zebrano},
                timeout=5,
            )
            if res.status_code == 201:
                return redirect(url_for("index"))
            error = res.json().get("detail", "Nie udało się utworzyć zbiórki")
        except Exception as e:
            error = str(e)
    return render_template("nowa.html", error=error)

@app.route("/zbiorka/<int:zbiorka_id>")
def szczegoly_zbiorki(zbiorka_id):
    error = request.args.get("error")
    try:
        res_z = requests.get(f"{BACKEND_URL}/api/zbiorki/{zbiorka_id}", timeout=5)
        if res_z.status_code == 404:
            return render_template("szczegoly.html", zbiorka=None, wplaty=[], error="Nie znaleziono zbiórki")
        zbiorka = res_z.json()
        res_w = requests.get(f"{BACKEND_URL}/api/zbiorki/{zbiorka_id}/wplaty", timeout=5)
        wplaty = res_w.json().get("wplaty", []) if res_w.status_code == 200 else []
        return render_template("szczegoly.html", zbiorka=zbiorka, wplaty=wplaty, error=error)
    except Exception as e:
        return render_template("szczegoly.html", zbiorka=None, wplaty=[], error=str(e))

@app.route("/zbiorka/<int:zbiorka_id>/wplac", methods=["POST"])
def dodaj_wplate(zbiorka_id):
    darczynca = request.form.get("darczynca", "").strip()
    try:
        kwota = float(request.form.get("kwota", 0))
        res = requests.post(
            f"{BACKEND_URL}/api/zbiorki/{zbiorka_id}/wplaty",
            json={"darczynca": darczynca, "kwota": kwota},
            timeout=5,
        )
        if res.status_code != 201:
            msg = res.json().get("detail", "Błąd dodawania wpłaty")
            return redirect(url_for("szczegoly_zbiorki", zbiorka_id=zbiorka_id, error=msg))
    except Exception as e:
        return redirect(url_for("szczegoly_zbiorki", zbiorka_id=zbiorka_id, error=str(e)))
    return redirect(url_for("szczegoly_zbiorki", zbiorka_id=zbiorka_id))

@app.route("/zbiorka/<int:zbiorka_id>/edytuj", methods=["POST"])
def edytuj_zbiorke(zbiorka_id):
    cel = request.form.get("cel", "").strip()
    try:
        zebrano = float(request.form.get("zebrano", 0))
        res = requests.put(
            f"{BACKEND_URL}/api/zbiorki/{zbiorka_id}",
            json={"cel": cel, "zebrano": zebrano},
            timeout=5,
        )
        if res.status_code != 200:
            msg = res.json().get("detail", "Błąd edycji zbiórki")
            return redirect(url_for("szczegoly_zbiorki", zbiorka_id=zbiorka_id, error=msg))
    except Exception as e:
        return redirect(url_for("szczegoly_zbiorki", zbiorka_id=zbiorka_id, error=str(e)))
    return redirect(url_for("szczegoly_zbiorki", zbiorka_id=zbiorka_id))

@app.route("/zbiorka/<int:zbiorka_id>/usun", methods=["POST"])
def usun_zbiorke(zbiorka_id):
    requests.delete(f"{BACKEND_URL}/api/zbiorki/{zbiorka_id}", timeout=5)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)