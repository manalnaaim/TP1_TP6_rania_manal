package ma.cours.avis;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestClientCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.http.client.SimpleClientHttpRequestFactory;

import java.net.http.HttpClient;
import java.time.Duration;

/**
 * Le transport HTTP du RestClient.
 *
 * La propriété sentiment.api.transport (jdk-http11 par défaut) sert au J8 à reproduire les pièges.
 */
@Configuration
public class ClientHttpConfig {

    private final Duration connexion;
    private final Duration lecture;
    private final String choix;

    public ClientHttpConfig(@Value("${sentiment.api.connect-timeout:3}") long connexion,
                            @Value("${sentiment.api.read-timeout:10}") long lecture,
                            @Value("${sentiment.api.transport:jdk-http11}") String choix) {
        this.connexion = Duration.ofSeconds(connexion);
        this.lecture = Duration.ofSeconds(lecture);
        this.choix = choix;
    }

    /** Construit le transport ; public et statique pour que les tests l'utilisent sans Spring. */
    public static JdkClientHttpRequestFactory transport(Duration connexion, Duration lecture) {
        HttpClient http = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(connexion)
                .build();
        JdkClientHttpRequestFactory fabrique = new JdkClientHttpRequestFactory(http);
        fabrique.setReadTimeout(lecture);
        return fabrique;
    }

    /** Le transport retenu selon sentiment.api.transport ; une valeur inconnue arrête le démarrage. */
    ClientHttpRequestFactory transportChoisi() {
        return switch (choix) {
            case "jdk-http11" -> transport(connexion, lecture);
            case "httpurlconnection" -> new SimpleClientHttpRequestFactory();
            case "jdk-defaut" -> new JdkClientHttpRequestFactory();
            default -> throw new IllegalArgumentException("sentiment.api.transport inconnu : " + choix
                    + " (attendu : jdk-http11, httpurlconnection ou jdk-defaut)");
        };
    }

    @Bean
    RestClientCustomizer transportJdk() {
        ClientHttpRequestFactory transport = transportChoisi();
        return builder -> builder.requestFactory(transport);
    }
}