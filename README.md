# techcorp-lab - platforma edukacyjna OWASP Top 10:2025

Środowisko do praktycznej nauki bezpieczeństwa aplikacji internetowych. Użytkownik
pracuje z realistycznym portalem firmowym TechCorp, który zawiera pięć podatności
z OWASP Top 10:2025, i uczy się je identyfikować, wykorzystywać oraz mitygować.

> **Uwaga.** Portal TechCorp jest celowo podatny. Uruchamiaj go tylko lokalnie,
> na własnym komputerze. Launcher publikuje porty wyłącznie na adresie 127.0.0.1,
> nie zmieniaj tego ustawienia i nie udostępniaj portalu w sieci.

Projekt składa się z dwóch części:

- **techcorp/** - podatna aplikacja (portal TechCorp), uruchamiana w kontenerze Docker (port 5000).
- **platforma/** - launcher sterujący kontenerem i pokazujący postęp rozwiązywania (port 8080).

## Wymagania

| | Windows | Linux |
|---|---|---|
| Docker | Docker Desktop, zainstalowany i uruchomiony | Docker Engine z włączoną usługą `docker` |
| Python | 3.11 lub nowszy (polecenie `python` lub `py`) | 3.11 lub nowszy (polecenie `python3`) |
| Git | Git for Windows | pakiet `git` |
| Wolne porty | 8080 i 5000 | 8080 i 5000 |

Zależności portalu instalują się wewnątrz kontenera przy budowaniu obrazu, więc nie
trzeba ich instalować ręcznie. Na komputerze potrzebna jest tylko zależność launchera.

### Przygotowanie Dockera na Linuksie

Launcher wywołuje polecenia `docker` z uprawnieniami zwykłego użytkownika. Na Linuksie
trzeba więc uruchomić usługę i dodać użytkownika do grupy `docker`
(przykład dla Arch Linux, w innych dystrybucjach zmienia się tylko instalacja pakietów):

```bash
sudo pacman -S docker git python
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

Po dodaniu do grupy wyloguj się i zaloguj ponownie. Sprawdź, czy Docker działa bez `sudo`:

```bash
docker run --rm hello-world
```

Nie uruchamiaj launchera przez `sudo`.

## Uruchomienie

### 1. Pobranie kodu

```
git clone https://github.com/Krzysiek-P/techcorp-lab
cd techcorp-lab/platforma
```

### 2. Środowisko wirtualne i zależność launchera

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Jeżeli PowerShell blokuje uruchomienie skryptu, użyj wiersza poleceń (cmd)
i polecenia `.venv\Scripts\activate.bat`.

Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Na części dystrybucji (m.in. Arch Linux, Debian 12, Ubuntu 23.04 i nowsze) instalacja
pakietów przez `pip` poza środowiskiem wirtualnym jest zablokowana
(błąd `externally-managed-environment`), dlatego na Linuksie środowisko wirtualne
jest wymagane.

### 3. Uruchomienie launchera

Upewnij się, że Docker działa (na Windows uruchom Docker Desktop), a następnie:

```
python platforma.py
```

W aktywnym środowisku wirtualnym polecenie `python` działa także na Linuksie.

### 4. Panel i portal

1. Otwórz panel: http://127.0.0.1:8080
2. Kliknij **Uruchom zadanie**. Przy pierwszym uruchomieniu launcher zbuduje obraz
   Dockera (pobiera `python:3.12-slim`, może to potrwać kilka minut),
   a następnie uruchomi kontener.
3. Otwórz portal przyciskiem **Otwórz zadanie** w panelu lub pod adresem http://127.0.0.1:5000

Przy kolejnym uruchomieniu wystarczy aktywować środowisko wirtualne (krok 2, bez
instalacji) i uruchomić launcher (krok 3).

## Dostęp

- Panel (launcher): http://127.0.0.1:8080
- Portal TechCorp: http://127.0.0.1:5000
- Konto startowe: `student` / `student123`

Hasło administratora nie jest podawane. Uprawnienia administratora zdobywa się w ramach zadań.

## Sterowanie z panelu

- **Uruchom zadanie** - buduje obraz (jeśli trzeba) i uruchamia kontener.
- **Reset** - tworzy kontener od nowa. Baza jest tworzona od zera, więc postęp wraca do 0/5.
- **Zatrzymaj** - zatrzymuje i usuwa kontener.

Panel odświeża postęp na bieżąco i po rozwiązaniu danej podatności odsłania jej wyjaśnienie
wraz z mitygacją.
