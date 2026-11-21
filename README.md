# owasp-lab - platforma edukacyjna OWASP Top 10:2025

Środowisko do praktycznej nauki bezpieczeństwa aplikacji internetowych. Użytkownik
pracuje z realistycznym portalem firmowym TechCorp, który zawiera pięć podatności
z OWASP Top 10:2025, i uczy się je identyfikować, wykorzystywać oraz mitygować.

Projekt składa się z dwóch części:

- **owasp-lab/** - podatna aplikacja (portal TechCorp), uruchamiana w kontenerze Docker (port 5000).
- **platforma/** - launcher sterujący kontenerem i pokazujący postęp rozwiązywania (port 8080).

## Wymagania

- **Docker Desktop** - zainstalowany i uruchomiony (launcher buduje i uruchamia kontener poleceniami `docker`).
- **Python 3.11+** - do uruchomienia launchera. Zależności podatnej aplikacji instalują się
  wewnątrz kontenera przy budowaniu obrazu, więc nie trzeba ich instalować ręcznie.

## Uruchomienie

1. Pobierz kod:
   ```
   git clone https://github.com/Krzysiek-P/owasp-lab
   cd owasp-lab
   ```

2. Zainstaluj zależność launchera:
   ```
   cd platforma
   pip install -r requirements.txt
   ```
   (opcjonalnie w wirtualnym środowisku: `python -m venv .venv` → `.venv\Scripts\activate` → `pip install -r requirements.txt`)

3. Upewnij się, że Docker Desktop jest uruchomiony.

4. Uruchom launcher:
   ```
   python platforma.py
   ```

5. Otwórz panel: http://127.0.0.1:8080

6. Kliknij **Uruchom zadanie**. Przy pierwszym uruchomieniu launcher sam zbuduje obraz
   Dockera (pobiera `python:3.12-slim`, może chwilę potrwać),
   a następnie wystartuje kontener.

7. Wejdź na portal: http://localhost:5000 (lub przyciskiem „Otwórz zadanie" w panelu).

## Dostęp

- Panel (launcher): http://127.0.0.1:8080
- Portal TechCorp: http://localhost:5000
- Konto startowe: `student` / `student123`

Hasło administratora nie jest podawane - uprawnienia administratora zdobywa się w ramach zadań.

## Sterowanie z panelu

- **Uruchom zadanie** - buduje obraz (jeśli trzeba) i startuje kontener.
- **Reset** - stawia kontener od nowa. Baza jest tworzona od zera, więc postęp wraca do 0/5.
- **Zatrzymaj** - zatrzymuje i usuwa kontener.

Panel odświeża postęp na bieżąco i po rozwiązaniu danej podatności odsłania jej mitygację.
