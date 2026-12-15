# Rezervacijos eigos patikra

## Taisyklė
„Peržiūrėti automobilį“ turi atidaryti automobilį su datomis ir kainomis. Visuose tolesniuose žingsniuose turi išlikti tas pats automobilis, datos, laikai ir pristatymas; rodomos kainos negali būti išgalvotos, o užimtos ar nepatikrintos datos negali praleisti kliento toliau.

## Patikrinti keliai
- Pradinis autoparko blokas (`V3TopDeals`) ir automobilių sąrašas (`Cars`): perskaityti; nuorodos atidaro automobilį, pašalinti kainų pakaitalai. Automobilių sąrašo Buso nuoroda papildomai išbandyta su tikrais duomenimis telefone ir kompiuteryje.
- Laisvų automobilių paieška (`AvailableCars`): perskaityta ir išbandyta. Paros dabar skaičiuojamos pagal 24 val. trukmę, įskaitant laikus; automobilio peržiūra nešoka į priedus. Nežinoma arba dar skaičiuojama logistika neperkeliama kaip nemokama.
- Visi keturi automobilio puslapių variantai (`SpaceTourerDetailPage`, `SlkDetailPage`, `BayonDetailPage`, `LegacyCarDetailPage`): perskaityti; naudoja bendrą kalendorių, pašalintos atsarginės kainos. Buso puslapis išbandytas naršyklėje; kitų trijų vaizdas atskirai nebandytas.
- Bendras `BookingCalendar`: išbandyta kainodara, užstatas, nepasiekiamos datos, vėlyvas konfliktas, kainų/datos paslaugos klaida bei pakartojimas. Užimtumo užklausos atšaukiamos uždarant puslapį; rankiniai blokai ir rezervacijos atnaujina kalendorių. Prieš tęsimą atliekama šviežia užimtumo patikra.
- `BookingContext` ir `ReservationDraftGuard`: 17 taisyklių testų apima pažeistą juodraštį, automobilių neatitikimą, sumų skaičiavimą ir išsaugojimą po atnaujinimo.
- Priedai, sąlygos, patvirtinimas: perskaityti ir išbandyti naršyklėje, taip pat grįžimas po atnaujinimo, paslaugų išsaugojimas, sąlygų perskaitymas ir privalomi kontaktai. Atsakomybės pasirinkimo puslapis perskaitytas; atskirai nebandytas.
- `InPersonBooking`: perskaityta kainų, užstato ir užimtumo logika; pašalintos kainų pakaitalos ir suderintos aktyvios būsenos bei vietinės datos. Administravimo langas neišbandytas prisijungus.
- `create_reservation`: perskaityti visi trys gyvi variantai. Naujiems užsakymams pašalintas 200 € pristatymo ribojimas, palikta neigiamų ir nebaigtinių sumų patikra; visi variantai atpažįsta `needs_resolution`. Esami įrašai nekeisti.
- `get_booked_ranges`, `get_blocked_dates`, `check_car_availability`: perskaitytos gyvos funkcijos, viešos užklausos papildomai panaudotos realioje eigoje.
- `ReservationReview` ir `create-stripe-payment`: perskaitytas sumos parinkimas; visos logistinės išlaidos perduodamos nekarpant. Naršyklėje mokėjimo ir laiško užklausos imituotos, tikras mokėjimas ir laiškas nesiųstas.
- `PaymentSuccess`, `PaymentCanceled`: perskaityti. Atšaukimo puslapis nebekeičia rezervacijos būsenos vien atidarius nuorodą. Mokėjimo atšaukimo vaizdas išbandytas imituotos eigos pabaigoje; tikras Stripe patvirtinimas nebandytas.
- `BookingForm` ir `config/pricing`: perskaityti; tai neimportuojamas senas kelias, dabartinė vieša eiga jo nenaudoja.

## Rezultatai ir ribos
- 17/17 Vitest taisyklių testų praėjo (`bun run test --maxWorkers=2`).
- 14/14 Python Playwright scenarijų praėjo (`bun run test:booking:e2e`). Visi kūrimo, laiškų ir mokėjimo atsakymai imituoti; testas nieko neįrašo į gyvą sistemą.
- Su tikrais automobilių ir užimtumo duomenimis Buso eiga iki mokėjimo mygtuko praėjo abiejuose ekranuose. Naršyklės klaidų šioje patikroje nebuvo.
- Naujausia kompiliavimo patikra: build OK. `git diff --check` be klaidų.
- Esamas `scripts/test-reservation-security.mjs` nepaleistas: jis gyvoje sistemoje kuria klientus ir rezervacijas, kurių pats neišvalo. Vietoj jo naudoti saugūs imituoti rašymai.
- Administravimo prisijungimas ir tikras Stripe mokėjimas nebuvo atlikti. Automatiniai testai sumažina regresijų riziką, tačiau negarantuoja, kad jokia nauja problema niekada neatsiras.
- Migracijų patikra pateikė 26 ankstesnius saugumo įspėjimus, nesusijusius su šiais pakeitimais; jie nepakeisti.
