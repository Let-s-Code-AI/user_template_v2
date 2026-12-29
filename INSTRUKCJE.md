# Instrukcja dla kursanta — Terraform + Claude Code na Azure

Masz własną, odizolowaną demo w Azure: jedną grupę zasobów (resource group) i tożsamość,
która ma prawo tworzyć zasoby **wyłącznie** w tej grupie. Poniżej krok po kroku, jak zacząć.

## 1. Czego potrzebujesz

- `terraform` >= 1.6
- `az` (Azure CLI)
- Claude Code (`claude` w terminalu albo rozszerzenie do VS Code); w GitHub Codespaces jest już zainstalowany
- konto z dostępem do Claude Code
- `jq`
- powłoka bash (macOS/Linux od razu, na Windowsie: WSL albo Git Bash)

## 2. Co dostajesz od prowadzącego

Jeden plik `studentNN.env` (np. `student03.env`) — Twoje dane logowania. Zawiera sekret,
więc traktuj go jak hasło: nie wysyłaj dalej, nie wklejaj do czatów ani do kodu.

## 3. Pierwsze uruchomienie

```bash
# 1. Schowaj plik z danymi logowania poza katalogiem roboczym
mkdir -p ~/.tf-training
mv student03.env ~/.tf-training/          # podmień na swój numer

# 2. Skopiuj szablon do swojego katalogu roboczego
cp -R student-template ~/tf-lab
cd ~/tf-lab

# 3. Wczytaj dane logowania do bieżącej sesji terminala
source ~/.tf-training/student03.env

# 4. (opcjonalnie) zaloguj `az` jako Twoja tożsamość — przydatne do `az resource list` itp.
./scripts/login.sh

# 5. Zainicjuj Terraform
terraform init

# 6. Uruchom Claude Code w tym katalogu (w tym samym terminalu)
claude
```

Krok 3 (`source ...`) musisz powtórzyć w **każdym nowym oknie terminala** — dane logowania
żyją tylko w bieżącej sesji, nigdzie nie są zapisywane na stałe.

Przy pierwszym uruchomieniu potwierdź, że ufasz folderowi. Bez tego ustawienia i hooki z `.claude/` nie zadziałają.
W Codespaces poświadczenia ustawiasz jako Codespaces secrets (patrz `.devcontainer/devcontainer.json`),
więc kroki 1 i 3 pomijasz.

## 4. Jak wygląda praca z Claude Code

1. Opisz, co ma zbudować (patrz przykłady od prowadzącego). Instrukcje repozytorium (`CLAUDE.md`) są dołączane automatycznie.
2. Claude edytuje pliki `.tf`, a po każdej edycji automatycznie odpala się `terraform fmt` i `validate`.
3. Claude puszcza `terraform plan` i pokazuje Ci podsumowanie. Komenda `/plan-review` daje recenzję planu od subagenta `tf-reviewer`.
4. **`terraform apply` wymaga Twojej zgody** — nie przejdzie z `-auto-approve`,
   zatwierdzasz uruchomienie polecenia, a `yes` wpisujesz sam.
5. Sprawdź efekt: `terraform output`, `az resource list -g $TF_VAR_resource_group_name -o table`.
6. Na koniec ćwiczenia posprzątaj: `terraform destroy` (też zatwierdzasz sam).

### Sprawdź plan przed `apply`

```bash
terraform plan -out=tfplan
terraform show -json tfplan | python3 scripts/plan_check.py -
```

Skrypt wyłapuje z planu zakazane usługi, zły region, zły rozmiar VM, więcej niż 1 VM i zmiany grupy zasobów.
Nie zastępuje polityk Azure ani przejrzenia planu.

## 5. Zasady demo — czego nie da się przeskoczyć

- Twoja grupa zasobów **już istnieje** — nie twórz jej, tylko odwołuj się do niej (`data`, nie `resource`).
- Wszystko powstaje w regionie `westeurope` — inne regiony blokuje polityka Azure.
- Maszyny wirtualne: tylko rozmiar `Standard_B1s`, **1 VM naraz**. Zanim postawisz kolejną,
  zrób `terraform destroy` na poprzedniej (limit CPU w regionie jest wspólny dla wszystkich kursantów).
- Zakazane (polityka Azure odrzuci `apply` mimo że `plan` przejdzie): Azure Firewall, Bastion,
  VPN/ExpressRoute Gateway, Application Gateway, NAT Gateway, AKS, Databricks, Synapse,
  Cosmos DB, Cognitive Services, Front Door/CDN i kilka innych drogich usług.
- Nazwy, które muszą być globalnie unikalne (storage account, Key Vault...), potrzebują losowego
  sufiksu — użyj `random_string`.
- Nie próbuj obchodzić uprawnień ani polityk. Jeśli dostaniesz `AuthorizationFailed` albo
  `RequestDisallowedByPolicy` — to twarda granica demo, nie błąd do "przechytrzenia".
  Poproś agenta o tańszą/mniejszą alternatywę albo zapytaj prowadzącego.

## 6. Typowe błędy

| Błąd | Co to znaczy |
|---|---|
| `AuthorizationFailed` | Próbujesz coś zrobić poza swoją grupą zasobów albo na uprawnieniu, którego nie masz. |
| `RequestDisallowedByPolicy` | Zasób jest zakazany albo region/SKU się nie zgadza — zobacz sekcję 5. |
| `QuotaExceeded` / brak dostępnego SKU | Masz już uruchomioną 1 VM — zrób najpierw `destroy`. |
| `AADSTS7000215` przy `az login` | Twój sekret wygasł (ważny 7 dni od wygenerowania) — zgłoś się do prowadzącego po nowy plik `.env`. |
| Claude pyta o zgodę na `terraform plan` albo nie stosuje się do zasad demo | Nie zaufałeś/aś folderowi (patrz koniec sekcji 3) albo uruchomiłeś/aś `claude` poza katalogiem projektu. Hooki sprawdzisz komendą `/hooks`. |

## 7. Na koniec szkolenia

```bash
terraform destroy
```

Posprzątaj wszystko, co stworzyłeś/aś, zanim skończysz. Prowadzący i tak usunie całą demo
po zajęciach, ale dobra praktyka to sprzątanie po sobie.
