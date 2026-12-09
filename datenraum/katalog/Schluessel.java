// Erzeugt beim ersten Start des Testbeds einen frischen Ed25519-Schlüssel für den Katalog (Construct-X registry): sein privater Teil
// geht als JWK in die Spring-Konfiguration des Katalogs (verifier-signing-key), sein öffentlicher Teil als
// DID-Dokument von did:web:katalog-did, damit die Wallets die Anfragen des Katalogs prüfen können. Nichts davon liegt
// im Repo. Aufruf (JDK 25, Quelltext-Start): java Schluessel.java <zielordner>
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyPairGenerator;
import java.util.Arrays;
import java.util.Base64;

public class Schluessel {
    public static void main(String[] args) throws Exception {
        Path ziel = Path.of(args[0]);
        String did = args.length > 1 ? args[1] : "did:web:katalog-did";
        // Nur einmal je Testbed: die Wallets merken sich das DID-Dokument; ein neuer Schlüssel bei laufendem Katalog
        // passte nicht mehr dazu. datenraum/start.sh stopp löscht das Volume und damit den Schlüssel.
        if (Files.exists(ziel.resolve("katalog.properties"))) {
            System.out.println("Schlüssel für " + did + " liegt schon vor");
            return;
        }
        var paar = KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
        byte[] pub = paar.getPublic().getEncoded();    // X.509: 12 Byte Kopf + 32 Byte Schlüssel
        byte[] priv = paar.getPrivate().getEncoded();  // PKCS#8: 16 Byte Kopf + 32 Byte Schlüssel
        var b64 = Base64.getUrlEncoder().withoutPadding();
        String x = b64.encodeToString(Arrays.copyOfRange(pub, pub.length - 32, pub.length));
        String d = b64.encodeToString(Arrays.copyOfRange(priv, priv.length - 32, priv.length));
        String kid = did + "#key-1";
        String jwkOeffentlich = "{\"kty\":\"OKP\",\"crv\":\"Ed25519\",\"x\":\"" + x + "\",\"kid\":\"" + kid + "\"}";
        String jwkPrivat = "{\"kty\":\"OKP\",\"crv\":\"Ed25519\",\"x\":\"" + x + "\",\"d\":\"" + d + "\",\"kid\":\"" + kid + "\"}";
        String doc = "{\"@context\":[\"https://www.w3.org/ns/did/v1\"],\"id\":\"" + did + "\",\"verificationMethod\":[{"
                + "\"id\":\"" + kid + "\",\"type\":\"JsonWebKey2020\",\"controller\":\"" + did + "\",\"publicKeyJwk\":"
                + jwkOeffentlich + "}],\"authentication\":[\"" + kid + "\"],\"assertionMethod\":[\"" + kid + "\"],"
                + "\"capabilityInvocation\":[\"" + kid + "\"]}";
        Files.createDirectories(ziel.resolve("oeffentlich/.well-known"));
        Files.writeString(ziel.resolve("oeffentlich/.well-known/did.json"), doc);
        Files.writeString(ziel.resolve("katalog.properties"),
                "federated-catalogue.dcp.verifier-signing-key=" + jwkPrivat + "\n");
        System.out.println("Schlüssel für " + did + " erzeugt");
    }
}
