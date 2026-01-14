from neo4j import GraphDatabase
import json
import os
import time

# -----------------------------
# Neo4j Bağlantı Ayarları
# -----------------------------
URI = "bolt://localhost:7687"
USERNAME = "neo4j"
PASSWORD = "neo4j123"

driver = None
selected_movie = None
last_movie_data = None

# -----------------------------
# Yardımcı Fonksiyonlar (CLI)
# -----------------------------
def clear():
    os.system("cls" if os.name == "nt" else "clear")

def loading(text):
    for i in range(3):
        print(f"\r{text}{'.' * (i+1)}", end="")
        time.sleep(0.3)
    print()

def fancy_menu():
    clear()
    print("\033[96m" + "═" * 45)
    print("🎬   M O V I E   G R A P H   P Y   🎬")
    print("═" * 45 + "\033[0m")
    print("\033[92m1️⃣  Film Ara")
    print("2️⃣  Film Detayı Göster")
    print("3️⃣  Seçili Film için graph.json Oluştur")
    print("4️⃣  Çıkış\033[0m")
    print("\033[96m" + "═" * 45 + "\033[0m")

# -----------------------------
# Neo4j Bağlantı
# -----------------------------
def connect_db():
    global driver
    try:
        driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
        driver.verify_connectivity()
        return True
    except:
        print("❌ Neo4j veritabanına bağlanılamadı.")
        return False

# -----------------------------
# Film Ara
# -----------------------------
def search_movie():
    global selected_movie

    keyword = input("🔎 Aranacak film adı: ").strip()
    if keyword == "":
        print("⚠️ Boş arama yapılamaz.")
        return

    with driver.session() as session:
        result = session.run(
            """
            MATCH (m:Movie)
            WHERE toLower(m.title) CONTAINS toLower($key)
            RETURN m.title AS title, m.released AS year
            ORDER BY year
            """,
            key=keyword
        )

        movies = list(result)
        if not movies:
            print("❌ Sonuç bulunamadı.")
            return

        print("\n🎞️ Bulunan Filmler:")
        for i, movie in enumerate(movies, 1):
            print(f"{i}) {movie['title']} ({movie['year']})")

        try:
            choice = int(input("\n👉 Film seç (numara): "))
            if 1 <= choice <= len(movies):
                selected_movie = movies[choice - 1]["title"]
                print(f"✅ Seçilen film: \033[93m{selected_movie}\033[0m")
            else:
                print("⚠️ Geçersiz seçim.")
        except:
            print("⚠️ Hatalı giriş.")

# -----------------------------
# Film Detayı
# -----------------------------
def show_movie_detail():
    global last_movie_data

    if selected_movie is None:
        print("⚠️ Önce film aramalısın.")
        return

    with driver.session() as session:
        result = session.run(
            """
            MATCH (m:Movie {title:$title})
            OPTIONAL MATCH (m)<-[:DIRECTED]-(d:Person)
            OPTIONAL MATCH (m)<-[:ACTED_IN]-(a:Person)
            RETURN m.title AS title,
                   m.released AS year,
                   m.tagline AS tagline,
                   collect(DISTINCT d.name) AS directors,
                   collect(DISTINCT a.name)[0..5] AS actors
            """,
            title=selected_movie
        )

        record = result.single()
        if not record:
            print("❌ Film bulunamadı.")
            return

        last_movie_data = record

        print("\n🎬 \033[96mFilm Detayı\033[0m")
        print("Ad:", record["title"])
        print("Yıl:", record["year"])
        print("Tagline:", record["tagline"] if record["tagline"] else "Yok")
        print("Yönetmenler:", ", ".join(record["directors"]) if record["directors"] else "Yok")
        print("Oyuncular:", ", ".join(record["actors"]) if record["actors"] else "Yok")

# -----------------------------
# graph.json Oluştur
# -----------------------------
def create_graph_json():
    if selected_movie is None:
        print("⚠️ Önce film seçmelisin.")
        return

    with driver.session() as session:
        result = session.run(
            """
            MATCH (m:Movie {title:$title})
            OPTIONAL MATCH (m)<-[:ACTED_IN]-(a:Person)
            OPTIONAL MATCH (m)<-[:DIRECTED]-(d:Person)
            RETURN m, a, d
            """,
            title=selected_movie
        )

        nodes = {}
        links = []

        for record in result:
            m = record["m"]
            if m.id not in nodes:
                nodes[m.id] = {
                    "id": m.id,
                    "label": "Movie",
                    "title": m["title"]
                }

            if record["a"]:
                a = record["a"]
                if a.id not in nodes:
                    nodes[a.id] = {
                        "id": a.id,
                        "label": "Person",
                        "name": a["name"]
                    }
                links.append({"source": a.id, "target": m.id, "type": "ACTED_IN"})

            if record["d"]:
                d = record["d"]
                if d.id not in nodes:
                    nodes[d.id] = {
                        "id": d.id,
                        "label": "Person",
                        "name": d["name"]
                    }
                links.append({"source": d.id, "target": m.id, "type": "DIRECTED"})

        graph = {"nodes": list(nodes.values()), "links": links}

        os.makedirs("exports", exist_ok=True)
        with open("exports/graph.json", "w", encoding="utf-8") as f:
            json.dump(graph, f, ensure_ascii=False, indent=2)

        print("✅ graph.json oluşturuldu → exports/graph.json")

# -----------------------------
# Menü
# -----------------------------
def menu():
    while True:
        fancy_menu()
        choice = input("\n👉 Seçiminizi giriniz: \033[93m")
        print("\033[0m", end="")

        if choice == "1":
            loading("🎞️ Film arama ekranı açılıyor")
            search_movie()
            input("\nDevam etmek için Enter...")
        elif choice == "2":
            loading("📄 Film detayları getiriliyor")
            show_movie_detail()
            input("\nDevam etmek için Enter...")
        elif choice == "3":
            loading("💾 graph.json hazırlanıyor")
            create_graph_json()
            input("\nDevam etmek için Enter...")
        elif choice == "4":
            print("\n👋 \033[91mProgramdan çıkılıyor...\033[0m")
            time.sleep(1)
            break
        else:
            print("\n⚠️ \033[91mGeçersiz seçim!\033[0m")
            time.sleep(1)

# -----------------------------
# Program Başlat
# -----------------------------
if connect_db():
    menu()
