from neo4j import GraphDatabase
import json
import os

URI = "neo4j://127.0.0.1:7687"
USER = "neo4j"
PASSWORD = "sude230723"

driver = None
selected_movie = None

def connect():
    global driver
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        print("Neo4j bağlantısı başarılı.")
    except Exception as e:
        print("Neo4j bağlantısı kurulamadı.")
        print(e)
        driver = None

def search_movie():
    global selected_movie

    if not driver:
        print("Bağlantı yok.")
        return

    keyword = input("Aranacak film adı: ").strip()
    if not keyword:
        print("Boş arama yapılamaz.")
        return

    with driver.session() as session:
        query = """
        MATCH (m:Movie)
        WHERE toLower(m.title) CONTAINS toLower($key)
        RETURN m.title AS title, m.released AS year
        ORDER BY m.released
        """
        results = session.run(query, key=keyword).data()

        if not results:
            print("Sonuç bulunamadı.")
            return

        print("\nFilmler:")
        for i, film in enumerate(results, 1):
            print(f"{i}. {film['title']} ({film['year']})")

        while True:
            try:
                choice = int(input("Film seç (numara): "))
                if 1 <= choice <= len(results):
                    selected_movie = results[choice - 1]["title"]
                    print(f"Seçilen film: {selected_movie}")
                    break
                else:
                    print("Geçersiz numara, tekrar deneyin.")
            except ValueError:
                print("Lütfen sayı girin.")

def movie_detail():
    if not selected_movie:
        print("Önce film seçmelisiniz.")
        return

    with driver.session() as session:
        query = """
        MATCH (m:Movie {title:$title})
        OPTIONAL MATCH (m)<-[:DIRECTED]-(d:Person)
        WITH m, collect(DISTINCT d.name) AS directors
        MATCH (m)<-[:ACTED_IN]-(a:Person)
        RETURN m.title AS title,
               m.released AS year,
               m.tagline AS tagline,
               directors,
               collect(DISTINCT a.name)[0..5] AS actors
        """
        result = session.run(query, title=selected_movie).single()

        print("\n--- Film Detayı ---")
        print("Film:", result["title"])
        print("Yıl:", result["year"])

        if result["tagline"]:
            print("Tagline:", result["tagline"])

        print("Yönetmenler:", ", ".join(result["directors"]) if result["directors"] else "Yok")
        print("Oyuncular:", ", ".join(result["actors"]) if result["actors"] else "Yok")

def create_graph_json():
    if not selected_movie:
        print("Önce film seçmelisiniz.")
        return

    os.makedirs("exports", exist_ok=True)

    with driver.session() as session:
        query = """
        MATCH (m:Movie {title:$title})<- [r]-(p:Person)
        RETURN m, p, type(r) AS rel
        """
        result = session.run(query, title=selected_movie)

        nodes = []
        links = []
        node_ids = {}

        def add_node(node, label):
            if node.element_id not in node_ids:
                node_ids[node.element_id] = len(node_ids)
                nodes.append({
                    "id": node_ids[node.element_id],
                    "label": label,
                    "name": node.get("title") or node.get("name")
                })

        for record in result:
            m = record["m"]
            p = record["p"]
            rel = record["rel"]

            add_node(m, "Movie")
            add_node(p, "Person")

            links.append({
                "source": node_ids[p.element_id],
                "target": node_ids[m.element_id],
                "type": rel
            })

        graph = {"nodes": nodes, "links": links}

        with open("exports/graph.json", "w", encoding="utf-8") as f:
            json.dump(graph, f, indent=2, ensure_ascii=False)

        print("graph.json oluşturuldu → exports/graph.json")

def menu():
    while True:
        print("\n1. Film Ara")
        print("2. Film Detayı Göster")
        print("3. Seçili Film için graph.json Oluştur")
        print("4. Çıkış")

        choice = input("Seçim: ")

        if choice == "1":
            search_movie()
        elif choice == "2":
            movie_detail()
        elif choice == "3":
            create_graph_json()
        elif choice == "4":
            print("Çıkılıyor...")
            break
        else:
            print("Geçersiz seçim.")

connect()
menu()

if driver:
    driver.close()