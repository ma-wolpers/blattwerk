# Fachkonventionen Mathematik

Diese Datei sammelt fachwissenschaftliche Festlegungen (Schreibweisen, Definitionen, Konventionen), die in allen Mathematik-Materialien einheitlich gelten sollen – in Aufgaben genauso wie in Musterlösungen. Didaktische und gestalterische Regeln für Arbeitsblätter stehen dagegen in `docs/intern/ARBEITSBLATT_NOTIZEN.md`.

## Definitionsmengen

- Definitionsmengen immer kanonisch als Menge angeben, nicht in Worten, und immer mit Doppelstrich-D (`\mathbb{D}`):

  | Schreibweise | Bedeutung |
  |---|---|
  | $\mathbb{D}=\mathbb{R}$ | alle reellen Zahlen |
  | $\mathbb{D}=\mathbb{R}\setminus\{0\}$ | alle reellen Zahlen außer $0$ |
  | $\mathbb{D}=\mathbb{R}^+$ | nur die positiven Zahlen |
  | $\mathbb{D}=\mathbb{R}^+_0$ | die nicht negativen Zahlen ($x\ge0$) |

## Potenzen mit Bruch-Exponent

- Potenzen mit Bruch-Exponent ($x^{\frac{1}{n}}$, allgemein $x^{\frac{m}{n}}$) sind **immer nur für $x\ge0$** definiert, auch bei ungeradem Nenner. Also z. B. $x^{\frac13}$ mit $\mathbb{D}=\mathbb{R}^+_0$.
- Grund: Nur so bleiben die Potenzgesetze widerspruchsfrei. Der Wert darf nicht davon abhängen, wie der Bruch im Exponenten geschrieben wird, z. B. $x^{\frac13}=x^{\frac26}=(x^2)^{\frac16}$. Für $x=-8$ ergäbe das links $-2$, rechts aber $64^{\frac16}=2$.
- Das Wurzelzeichen ist von dieser Festlegung nicht betroffen: $\sqrt[3]{-8}=-2$ ist in Ordnung. Die Einschränkung gilt nur für die Potenzschreibweise.

## Empirische Varianz und Standardabweichung

- Die empirische Varianz teilt durch $n$, nicht durch $n-1$: $s^2=\frac{1}{n}\sum_{i=1}^{n}(x_i-\bar{x})^2$. Die empirische Standardabweichung ist ihre Wurzel.
- Beim TI-Nspire (Statistik mit einer Variablen) ist das der Wert $\sigma x$, nicht $sx$ (der teilt durch $n-1$). Materialien, die den GTR einsetzen, nennen deshalb $\sigma x$.

## Dreiecke: Bezeichnungen und Umlaufsinn

- Ecken A, B, C gegen den Uhrzeigersinn. Die Seite liegt der gleichnamigen Ecke gegenüber: $a = \overline{BC}$, $b = \overline{AC}$, $c = \overline{AB}$. Die Winkel heißen nach ihrer Ecke: $\alpha$ bei A, $\beta$ bei B, $\gamma$ bei C.
- Konstruieren aus der Grundseite: $c$ wird gezeichnet, C liegt links von A→B (bei waagerechter Grundseite oberhalb). Die Konstruktionen in `:::geometry` (`Dreieckspunkt`) folgen dieser Lage.
- Winkel werden gegen den Uhrzeigersinn gemessen, 0° zeigt nach rechts (Einheitskreis). Der Winkel $\angle ASB$ läuft vom Schenkel SA zum Schenkel SB. Im Dreieck ABC ist deshalb `Winkel(B, A, C)` der Innenwinkel α; mit vertauschten Schenkeln entsteht 360° − α.
- Winkelmarken: Bogen am Scheitel, ein rechter Winkel als Bogen mit Punkt (nicht als Quadrat); der Punkt sitzt in der Mitte der Bogenfläche (Schwerpunkt des Sektors). Punkt und Maß sagen dasselbe, deshalb trägt ein rechter Winkel entweder den Punkt oder sein Maß, nie beides; ist das Maß eine Lücke, verriete der Punkt die Lösung. Gleich große Winkel tragen gleich viele Bögen, gleich lange Strecken gleich viele Querstriche (`marks=1…3`).
- Winkelmaße stehen im Winkel zwischen den Schenkeln, möglichst innerhalb des Bogens (der Bogen wird dafür größer); nur bei sehr spitzen Winkeln steht das Maß jenseits des Bogens, aber weiter zwischen den Schenkeln.
- Maße auf dem Blatt: Längen und Flächen mit höchstens einer Nachkommastelle, Winkel ganzzahlig in Grad. Mit Einheit (`unit=cm`) sollte auch der Maßstab stimmen (`scale=1cm`), sonst passen Zahl und gezeichnete Länge nicht zusammen.
