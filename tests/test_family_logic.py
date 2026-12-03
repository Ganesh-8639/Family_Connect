"""
Family-logic tests.  Run on an EMPTY test database:

    python database_setup.py
    python tests/test_family_logic.py

It creates demo accounts, replays real invitation stories (wife / fiancé, father with
two sons, a three-generation family) and checks every relationship name.
WARNING: it inserts demo users - do not run it on your live database.
"""
import sys, bcrypt
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
from database import get_connection
from invitation_manager import create_invitation, accept_invitation
from family_tree_builder import get_user_tree_data, calculate_generations
pw = bcrypt.hashpw(b"Demo@1234", bcrypt.gensalt()).decode()
c = get_connection(); cur = c.cursor()
def U(name, gender, dob=None):
    email=name.lower().replace(" ","")+"@x.com"
    cur.execute("INSERT INTO users (full_name,email,password_hash) VALUES (%s,%s,%s)",(name,email,pw)); u=cur.lastrowid
    cur.execute("INSERT INTO family_profiles (user_id,gender,date_of_birth) VALUES (%s,%s,%s)",(u,gender,dob)); c.commit(); return u
def family(uid,name):
    cur.execute("INSERT INTO families (family_name,created_by_user_id) VALUES (%s,%s)",(name+" family",uid)); f=cur.lastrowid
    cur.execute("INSERT INTO family_people (family_id,account_user_id,full_name,email,is_family_creator) VALUES (%s,%s,%s,%s,TRUE)",(f,uid,name,name.lower().replace(" ","")+"@x.com")); c.commit(); return f
def person(uid,fam):
    cur.execute("SELECT person_id FROM family_people WHERE account_user_id=%s AND family_id=%s",(uid,fam)); return cur.fetchone()[0]
def invite(fam,inviter,name,rel,uid):
    ok,msg,tok=create_invitation(fam,inviter,person(inviter,fam),name,rel,name.lower().replace(" ","")+"@x.com"); assert ok,msg
    r=accept_invitation(tok,uid,rel); assert r[0],r; c.commit()
def view(uid):
    d=get_user_tree_data(uid); g=calculate_generations(d); n={m["person_id"]:m["full_name"] for m in d["members"]}
    rows={}
    for p,x in g["generations"].items(): rows.setdefault(x,[]).append(f'{n[p]}[{g["labels"].get(p)}]')
    return g,n,rows
fails=[]
def expect(cond,msg):
    print(("  PASS " if cond else "  FAIL ")+msg)
    if not cond: fails.append(msg)

print("A) father invites mother as WIFE and as FIANCE")
for rel in ("Wife","Fiancé","Spouse"):
    f=U("Dad "+rel,"Male"); m=U("Mom "+rel,"Female"); fam=family(f,"Dad "+rel); invite(fam,f,"Mom "+rel,rel,m)
    g,n,rows=view(f); expect(len(g["spouse_edges"])==1, f"{rel}: spouse line exists (drawn between the two)")
    expect(len(set(g["generations"].values()))==1, f"{rel}: both in the same generation row")
    g2,n2,rows2=view(m); expect(any("Dad" in x for x in rows2[0]), f"{rel}: mother's tree also shows the father -> {rows2[0]}")
print("B) father invites two sons as SON")
d=U("Dad Two","Male"); s1=U("Elder Son","Male","2000-01-01"); s2=U("Younger Son","Male","2004-01-01"); fam=family(d,"Dad Two")
invite(fam,d,"Elder Son","Son",s1); invite(fam,d,"Younger Son","Son",s2)
g,n,rows=view(d); print("   dad's view:",rows)
expect(rows.get(1) and len(rows[1])==2,"both sons are in the SAME row below the father")
g,n,rows=view(s1); print("   elder's view:",rows)
expect(any("Younger Son[Younger Brother]" in x for x in rows[0]),"elder son sees 'Younger Brother' (from dates of birth)")
g,n,rows=view(s2); expect(any("Elder Son[Elder Brother]" in x for x in rows[0]),"younger son sees 'Elder Brother'")

G1=U("Grandpa Raju","Male","1945-03-01"); G2=U("Grandma Sita","Female","1948-06-02")
D=U("Dad Venkat","Male","1972-05-05"); M=U("Mom Lakshmi","Female","1975-08-09"); MD=U("Father Rao","Male","1948-02-02")
K1=U("Kid Arjun","Male","2012-01-01"); K2=U("Kid Divya","Female","2015-02-02")
UN=U("Uncle Suresh","Male","1976-07-07"); AU=U("Aunty Radha","Female","1978-09-09"); CO=U("Cousin Rahul","Male","2010-10-10")
fam=family(G1,"Grandpa Raju")
invite(fam,G1,"Grandma Sita","Wife",G2); invite(fam,G1,"Dad Venkat","Son",D); invite(fam,G1,"Uncle Suresh","Son",UN)
invite(fam,D,"Mom Lakshmi","Wife",M); invite(fam,D,"Kid Arjun","Son",K1); invite(fam,D,"Kid Divya","Daughter",K2)
invite(fam,M,"Father Rao","Father",MD)
invite(fam,UN,"Aunty Radha","Wife",AU); invite(fam,UN,"Cousin Rahul","Son",CO)
def lab(uid):
    g,n,rows=view(uid); return {n[p]:g["labels"].get(p) for p in g["generations"]}, g, rows
def check(who,uid,exp):
    L,g,rows=lab(uid); print(f"\n {who}:"); 
    for gen in sorted(rows): print(f"   gen {gen:+d}: {', '.join(rows[gen])}")
    for name,want in exp.items(): expect(L.get(name)==want, f"{name} -> {want!r}   (got {L.get(name)!r})")
    expect(not g["unassigned_person_ids"],"nobody hidden")
check("DAD VENKAT",D,{"Grandpa Raju":"Father","Grandma Sita":"Mother","Uncle Suresh":"Younger Brother","Aunty Radha":"Sister-in-law","Cousin Rahul":"Nephew","Mom Lakshmi":"Wife","Kid Arjun":"Son","Kid Divya":"Daughter","Father Rao":"Father-in-law"})
check("COUSIN RAHUL",CO,{"Grandpa Raju":"Paternal Grandfather","Grandma Sita":"Paternal Grandmother","Dad Venkat":"Paternal Uncle (Elder)","Uncle Suresh":"Father","Aunty Radha":"Mother","Mom Lakshmi":"Aunt","Kid Arjun":"Cousin Brother","Kid Divya":"Cousin Sister"})
check("KID ARJUN",K1,{"Mom Lakshmi":"Mother","Dad Venkat":"Father","Grandpa Raju":"Paternal Grandfather","Father Rao":"Maternal Grandfather","Uncle Suresh":"Paternal Uncle (Younger)","Cousin Rahul":"Cousin Brother","Kid Divya":"Younger Sister"})
check("MOM LAKSHMI",M,{"Father Rao":"Father","Dad Venkat":"Husband","Kid Arjun":"Son","Grandpa Raju":"Father-in-law","Grandma Sita":"Mother-in-law","Uncle Suresh":"Brother-in-law"})
print("\n",len(fails),"FAILURES"); [print("  -",f) for f in fails]
