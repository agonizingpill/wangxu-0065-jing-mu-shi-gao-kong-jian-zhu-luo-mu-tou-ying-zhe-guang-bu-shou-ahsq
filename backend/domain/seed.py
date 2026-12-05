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

        # A second venue with four rolls whose outer tags were mixed on the
        # return cart.  Old readings come from the previous lending cycle; new
        # readings are taken at the strike.  Residual tags are deliberately
        # crossed inside each reading group so dismantling one roll can resolve
        # its group.
        cursor.execute("INSERT INTO strike_calls VALUES('CALL-MIX','Mixed tag venue','PAD-11') ON CONFLICT DO NOTHING")
        cursor.executemany("INSERT INTO shade_rolls(code,strike,label,material,length_m,old_diameter_mm,old_width_mm) "
                           "VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",[
            ("MIX-A","CALL-MIX","TAG-MIX-A","woven",32,300,1200),
            ("MIX-B","CALL-MIX","TAG-MIX-B","woven",28,312,1206),
            ("MIX-C","CALL-MIX","TAG-MIX-C","woven",11,600,2000),
            ("MIX-D","CALL-MIX","TAG-MIX-D","woven",9,606,2004),
        ])
        cursor.executemany("INSERT INTO field_rolls(code,strike,material,new_diameter_mm,new_width_mm,residual_tag,measured_by) "
                           "VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",[
            ("MIX-F1","CALL-MIX","woven",304,1202,"TAG-MIX-B","operator"),
            ("MIX-F2","CALL-MIX","woven",308,1204,"TAG-MIX-A","operator"),
            ("MIX-F3","CALL-MIX","woven",602,2002,"TAG-MIX-D","operator"),
            ("MIX-F4","CALL-MIX","woven",604,2003,"TAG-MIX-C","operator"),
        ])
