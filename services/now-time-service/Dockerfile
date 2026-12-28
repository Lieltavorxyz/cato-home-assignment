# Stages: lint -> formatting check, test -> unit tests, runtime -> final image.
FROM eclipse-temurin:21-jdk AS base
WORKDIR /app
COPY gradlew settings.gradle build.gradle ./
COPY gradle gradle
# Download dependencies in their own layer, so code changes do not repeat it.
RUN ./gradlew --no-daemon dependencies > /dev/null
COPY src src

FROM base AS lint
RUN ./gradlew --no-daemon spotlessCheck

FROM base AS test
RUN ./gradlew --no-daemon test

FROM base AS build
RUN ./gradlew --no-daemon bootJar

FROM eclipse-temurin:21-jre-alpine AS runtime
WORKDIR /app
COPY --from=build /app/build/libs/*.jar app.jar
USER 1000
EXPOSE 8080
CMD ["java", "-jar", "app.jar"]
