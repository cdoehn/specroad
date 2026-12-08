# PLAN-BASELINES-850 — archivierte Pläne und ausdrückliche Releaseprüfung

29. November 2026; SPECROAD-DECISION-1 und Vertrag 4. Das native Result
`45eeaf6d04fb2fdc3b9aa9cc6a5d631abd32d2aa7dae121a675a1bb92715a99a`
bestätigt 21.p.C, damit 939/999 Produktpositionen. 21.q ist vollständig offen.

X.7/X.10 und SR-REQ-0773/0774 verlangen ganze Träger, Varianten und optionale
Release-Planprüfungen. Der bestehende Baselinecode archiviert Artefakte als
JSON, die geschlossene Releasepolicy v1 hat kein Feld für die optionale
Planabdeckung. Die exakte Archivzeile und der zusätzliche Policyselektor
waren nicht festgelegt. Diese normale technische Detaillücke wird vor dem
abhängigen Code geklärt; die fachliche Befugnis folgt aus SPECROAD-DECISION-1,
nicht allein aus Control.

Alternativen: JSON-Schatten verletzen X.2; ausgeschnittene Markdownteile
verlieren Trägerbytes; eine globale automatische Planpflicht verändert die
bisherige Releaseabnahme. Gewählt sind native Originalobjekte mit vollständigem
Projektionsindex und eine ausdrücklich versionierte optionale Policy. Diese
kleinste additive Lösung wahrt bestehende Daten, Formate ohne Pläne, acht Gates
und menschliche Reviews. Sie ist ohne Quellumschreibung zurücknehmbar; neue
Archivrollen/Policies dürfen dabei nicht als alte Unterstützung ausgegeben werden.

Normativ ist X.10.3. Die ungeteilte Gruppe 21.q.W/R/C implementiert Baselines,
atomare Scopes und Varianten, Release/Milestone/Roadmap sowie die optionale
Coverageprüfung. W erhält positive native Archiv-/Scope-/Releasefälle, R
Originaländerungen, partielle Grenzen, Varianten, alternative Vollpfade und
fehlende aktuelle Test-/Task-/Evidencebelege. C konsolidiert nur Struktur und
erhält alle Oracles. Jede Stage benötigt ihr eigenes Apply-Gate. Kein
Dev-Verhaltenstest, keine Scopeverkleinerung, kein vorweggenommener Erfolg.
21.r und alle gemeinsamen Endabnahmen bleiben eigenständige offene Schritte.
Ressourcenmessungen bleiben gemäß RESOURCE-FINAL-809 bis zur Endabnahme offen.
