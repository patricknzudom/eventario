#!/usr/bin/env python3
# Retire de data.json les jours deja passes (avant hier) et les evenements
# « toute la semaine » termines. Hier est garde : la vue semaine commence
# la veille, et le bilan de la veille doit rester lisible.
import datetime, json, os, sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RACINE, 'data.json')


def main():
    aujourdhui = datetime.date.today()
    limite = (aujourdhui - datetime.timedelta(days=1)).isoformat()
    d = json.load(open(DATA, encoding='utf-8'))
    avant = 0
    apres = 0
    for w in d.get('weeks', []):
        gardes = []
        for day in w.get('days', []):
            avant += len(day.get('events', []))
            if day.get('date', '') >= limite:
                gardes.append(day)
            else:
                apres += len(day.get('events', []))
        w['days'] = gardes
        w['allWeek'] = [e for e in w.get('allWeek', []) if e.get('date', '') >= limite]
    # Une semaine sans jour ne sert a rien.
    d['weeks'] = [w for w in d.get('weeks', []) if w.get('days')]
    json.dump(d, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('limite gardee:', limite, '| evenements retires:', apres, '| restants:', avant - apres)


if __name__ == '__main__':
    main()
