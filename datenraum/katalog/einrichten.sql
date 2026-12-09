-- Gespeicherte Mitgliedsabfrage des Katalogs auf den Nachweistyp des Construct-X-Testbeds stellen: Abfrageart SCOPE
-- mit der IRI des Typs statt der fest eingebauten MEMBERSHIP-Abfrage mit dem Kurznamen. Der Katalog fragt damit bei
-- der Wallet des Aufrufers genau den MembershipCredential an, den auch die Konnektoren prüfen.
UPDATE dcp_presentation_request_definitions
   SET query_kind = 'SCOPE',
       scopes = '["org.eclipse.dspace.dcp.vc.type:https://w3id.org/constructx/credentials/v0.1/MembershipCredential"]'
 WHERE id = 'asset-write';
SELECT id, purpose, query_kind, scopes FROM dcp_presentation_request_definitions;
