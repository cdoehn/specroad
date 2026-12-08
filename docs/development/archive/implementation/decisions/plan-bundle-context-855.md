# PLAN-BUNDLE-CONTEXT-855 — originale Planquellen als Prüfkontext

30. November 2026; delegiert gemäß SPECROAD-DECISION-1, Vertrag 4.
Das gebundene Result b8d4c493f628c8319cab3feae8c574baee90141fc6b3d494c1d47057ded79b42
bestätigt 21.r.C und 945/999. Geprüfte Basis: X.2/X.10, E.3.2,
W.1–W.7, SR-REQ-0776, SR-VER-0058 sowie die tatsächlichen Bundle-,
Partial- und Transportleser. 21.s ist vollständig offen.

E.3.2 beschreibt nur native JSON-Endpunktoriginale, X.10 verbietet eine zweite
Planquelle. Ein synthetisches JSON-Ziel verlöre die native Quellenprüfung.
Die vollständige Aufnahme eines außenliegenden Plans als reguläres Mitglied
würde den Scope erweitern. Ein frei wählbares Kontextmanifest böte unnötige
Auflösungsvarianten. Gewählt wird die kleinste additive Variante: ein fester
ID-basierter Markdownpfad je tatsächlich benötigtem Träger, mit dem bestehenden
Parser geprüft, getrennt von regulärer Closure und Modellressourcen.

X.10.5 präzisiert den vorhandenen Umfang ohne neue Anforderung oder Produktposition.
Bestehende JSON-Kontexte, Scope-, Review-, Sicherheits- und Runtimeverträge
bleiben bestehen. Quellen und historische Belege werden nicht umgeschrieben.
Die additive Regel ist ohne Datenmigration rücknehmbar. Keine externe Tatsache,
menschliche Zustimmung oder vorhandene Abnahme wird erfunden.

21.s.W/R/C bleibt ungeteilt: vollständige Voll-/Teilbundles und nativer W-Rundweg
mit gemischten Proposals. Abnahmen: exakte Träger, atomare Closure, native
Boundary-Prüfung, keine Mitgliedschaft des Kontexts, Modell-/PYZ-Rundweg,
originale Result-/Runtimebindung, lokale Draft-/Review-/Apply-Trennung.
Negative Abnahmen: falscher Pfad/Hash, fehlende/zusätzliche Quellen, ignorierte
Pflichtdaten, stale Eingaben, Fremdpayload, Abbruch und gefälschte Freigaben.
21.t folgt vollständig im bestätigten Plan. Jedes W/R/C behält sein eigenes
Apply-Gate; Dev führt keine Verhaltenstests aus. Ressourcenabschluss bleibt offen.
