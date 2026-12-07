from sqlalchemy import select

from backoffice.models import Commande


def _commande(session, scenario: str) -> Commande:
    return session.scalars(select(Commande).where(Commande.scenario == scenario)).first()


def test_health(client):
    assert client.get("/health").json() == {"statut": "ok"}


def test_le_scenario_ne_fuit_jamais(client, session):
    ref = _commande(session, "perdu").reference
    for url in (f"/commandes/{ref}", f"/commandes/{ref}/colis", f"/commandes/{ref}/factures"):
        assert "scenario" not in client.get(url).text


def test_commande_avec_lignes_et_produits(client, session):
    commande = _commande(session, "normal_livree")
    corps = client.get(f"/commandes/{commande.reference.lower()}").json()
    assert corps["reference"] == commande.reference
    assert corps["lignes"][0]["produit"]["nom"]


def test_suivi_colis_perdu(client, session):
    ref = _commande(session, "perdu").reference
    colis = client.get(f"/commandes/{ref}/colis").json()[0]
    assert colis["statut"] == "perdu"
    assert client.get(f"/colis/{colis['numero_suivi']}").json()["evenements"]


def test_chercher_client_par_email_et_telephone(client, session):
    c = _commande(session, "retard").client
    assert client.get("/clients", params={"email": c.email.upper()}).json()[0]["id"] == c.id
    assert client.get("/clients", params={"telephone": c.telephone}).json()[0]["id"] == c.id
    assert client.get("/clients").status_code == 422


def test_404(client):
    assert client.get("/commandes/BA-000").status_code == 404
    assert client.get("/colis/XX0").status_code == 404
