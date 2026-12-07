from backoffice.config import settings
from tests.test_api import _commande


def _demande(commande, montant, cle, **extra):
    return {
        "commande_id": commande.id,
        "montant_centimes": montant,
        "motif": "colis perdu",
        "cle_idempotence": cle,
        **extra,
    }


def test_rejouer_la_meme_demande_ne_rembourse_qu_une_fois(client, session):
    commande = _commande(session, "perdu")
    montant = min(commande.montant_total_centimes, settings.plafond_remboursement_auto_centimes)
    premiere = client.post("/remboursements", json=_demande(commande, montant, "cle-test-0001"))
    seconde = client.post("/remboursements", json=_demande(commande, montant, "cle-test-0001"))
    assert (premiere.status_code, seconde.status_code) == (201, 200)
    assert premiere.json()["id"] == seconde.json()["id"]
    ref = commande.reference
    assert len(client.get(f"/commandes/{ref}/remboursements").json()) == 1


def test_cle_reutilisee_pour_autre_montant(client, session):
    commande = _commande(session, "perdu")
    client.post("/remboursements", json=_demande(commande, 100, "cle-test-0002"))
    r = client.post("/remboursements", json=_demande(commande, 200, "cle-test-0002"))
    assert r.status_code == 409


def test_au_dela_du_plafond_il_faut_un_humain(client, session):
    commande = next(
        c
        for c in [_commande(session, s) for s in ("perdu", "retard", "normal_livree")]
        if c.montant_total_centimes > settings.plafond_remboursement_auto_centimes
    )
    montant = commande.montant_total_centimes
    sans = client.post("/remboursements", json=_demande(commande, montant, "cle-test-0003"))
    assert sans.status_code == 422
    assert sans.json()["detail"]["code"] == "validation_humaine_requise"
    avec = client.post(
        "/remboursements",
        json=_demande(commande, montant, "cle-test-0004", valide_par="conseiller-7"),
    )
    assert avec.status_code == 201


def test_jamais_plus_que_le_montant_de_la_commande(client, session):
    commande = _commande(session, "deja_rembourse")  # déjà remboursée en totalité
    r = client.post("/remboursements", json=_demande(commande, 1, "cle-test-0005"))
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "depasse_montant_commande"
