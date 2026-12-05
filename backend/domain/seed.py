"""Synthetic strike pull rolls, two archive clusters and loose tails."""


def seed(conn):
    with conn.cursor() as cursor:
        cursor.execute("INSERT INTO strike_calls VALUES('CALL-ELM','Elm wall show','PAD-07') ON CONFLICT DO NOTHING")
        cursor.executemany("INSERT INTO shade_rolls(code,strike,label,material,length_m) VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",[
            ("ROLL-A","CALL-ELM","TAG-A","woven",21),
            ("ROLL-B","CALL-ELM","TAG-B","woven",20),
            ("ROLL-C","CALL-ELM","TAG-C","woven",30),
        ])
        cursor.executemany("INSERT INTO cabinets VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING",[
            ("CAB-07","CALL-ELM",20,3000),("CAB-08","CALL-ELM",9,3000),
        ])
        samples=[]
        for group,mid in [(1,(6.0,180,1200)),(2,(8.0,360,2220))]:
            for i in range(15):
                samples.append((f"WR-{group}-{i:02}","woven",mid[0]+(((i*5)%13)-6)*.04,
                                mid[1]+((i*7)%9)-4,mid[2]+((i*11)%11)-5+i%6))
        cursor.executemany("INSERT INTO archived_wraps VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",samples)
