from app.models import clients_table


def test_existing_clients_table_registered():
    assert clients_table.name == "Clients"
    assert clients_table.schema == "dbo"


def test_client_id_column_registered():
    assert "clientId" in clients_table.columns