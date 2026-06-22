
import random
import os
import sys
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

# ══════════════════════════════════════════════════════════════
# IMPORTAÇÃO DO CONECTOR MySQL
# ══════════════════════════════════════════════════════════════
try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
except ImportError:
    print("╔══════════════════════════════════════════════════════╗")
    print("║  ERRO: mysql-connector-python não está instalado!   ║")
    print("║  Execute: pip install mysql-connector-python        ║")
    print("╚══════════════════════════════════════════════════════╝")
    sys.exit(1)


# ══════════════════════════════════════════════════════════════
# ESTRUTURA DE DADOS - DATACLASS PARA PERGUNTA
# ══════════════════════════════════════════════════════════════
@dataclass
class Pergunta:
    """
    Estrutura (dataclass) que representa uma pergunta do quiz.

    Atributos:
        id            : Identificador único da pergunta na BD
        categoria     : Categoria temática (ex: Ciência, História)
        pergunta      : Texto da pergunta
        opcao_a       : Opção A de resposta
        opcao_b       : Opção B de resposta
        opcao_c       : Opção C de resposta
        opcao_d       : Opção D de resposta
        resposta_correta : Letra da resposta correta (A, B, C ou D)
        dificuldade   : Nível de dificuldade (facil, medio, dificil)
        data_criacao  : Data e hora de criação do registo
    """
    id: int
    categoria: str
    pergunta: str
    opcao_a: str
    opcao_b: str
    opcao_c: str
    opcao_d: str
    resposta_correta: str
    dificuldade: str = "medio"
    data_criacao: Optional[datetime] = None

    def mostrar(self, numero: int) -> None:
        """Apresenta a pergunta formatada no terminal."""
        print(f"\n{'─' * 60}")
        print(f"  Pergunta {numero} | Categoria: {self.categoria} | "
              f"Dificuldade: {self.dificuldade.upper()}")
        print(f"{'─' * 60}")
        print(f"\n  {self.pergunta}\n")
        print(f"    A) {self.opcao_a}")
        print(f"    B) {self.opcao_b}")
        print(f"    C) {self.opcao_c}")
        print(f"    D) {self.opcao_d}")
        print()

    def verificar_resposta(self, resposta: str) -> bool:
        """Verifica se a resposta dada está correta."""
        return resposta.upper() == self.resposta_correta.upper()

    def obter_resposta_completa(self) -> str:
        """Retorna o texto completo da resposta correta."""
        mapa = {
            'A': self.opcao_a,
            'B': self.opcao_b,
            'C': self.opcao_c,
            'D': self.opcao_d
        }
        return mapa.get(self.resposta_correta.upper(), "Desconhecida")


# ══════════════════════════════════════════════════════════════
# CLASSE DE CONEXÃO À BASE DE DADOS (Laragon / MySQL)
# ══════════════════════════════════════════════════════════════
class BaseDeDados:
    """
    Gere a conexão com a base de dados MySQL no Laragon.
    Centraliza todas as operações de acesso à BD.
    """

    # Configuração de conexão ao Laragon (MySQL)
    CONFIG = {
        'host': 'localhost',
        'user': 'root',
        'password': '',
        'database': 'quiz_conhecimentos',
        'charset': 'utf8mb4',
        'collation': 'utf8mb4_unicode_ci'
    }

    def __init__(self):
        """Inicializa a conexão com a base de dados."""
        self.conexao = None
        self.cursor = None

    def conectar(self) -> bool:
        """
        Estabelece a conexão com a base de dados MySQL.
        Retorna True se a conexão for bem-sucedida.
        """
        try:
            self.conexao = mysql.connector.connect(**self.CONFIG)
            self.cursor = self.conexao.cursor(dictionary=True)
            return True
        except MySQLError as erro:
            print(f"\n  ⚠ Erro ao conectar à base de dados: {erro}")
            print("  Verifique se o Laragon está ativo e o MySQL a correr.")
            return False

    def desconectar(self) -> None:
        """Fecha a conexão com a base de dados."""
        if self.cursor:
            self.cursor.close()
        if self.conexao and self.conexao.is_connected():
            self.conexao.close()

    def executar(self, query: str, params: tuple = None) -> bool:
        """Executa uma query de escrita (INSERT, UPDATE, DELETE)."""
        try:
            self.cursor.execute(query, params)
            self.conexao.commit()
            return True
        except MySQLError as erro:
            print(f"\n  ⚠ Erro na operação: {erro}")
            self.conexao.rollback()
            return False

    def consultar(self, query: str, params: tuple = None) -> list:
        """Executa uma query de leitura (SELECT) e retorna os resultados."""
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except MySQLError as erro:
            print(f"\n  ⚠ Erro na consulta: {erro}")
            return []


# ══════════════════════════════════════════════════════════════
# CLASSE PRINCIPAL - GESTÃO DO QUIZ
# ══════════════════════════════════════════════════════════════
class GestorQuiz:
    """
    Classe principal que gere todas as funcionalidades do quiz:
    - CRUD de perguntas (Criar, Ler, Atualizar, Eliminar)
    - Seleção aleatória de perguntas
    - Avaliação do jogador
    - Classificação final
    """

    # Constantes de classificação
    CLASSIFICACOES = [
        (100, "🏆 EXCELENTE! Pontuação perfeita!"),
        (80, "🥇 MUITO BOM! Ótimo conhecimento!"),
        (60, "🥈 BOM! Conhecimento sólido."),
        (40, "🥉 SUFICIENTE. Pode melhorar."),
        (20, "📚 INSUFICIENTE. Precisa estudar mais."),
        (0, "❌ FRACO. Recomendamos muita revisão.")
    ]

    NUM_PERGUNTAS_JOGO = 10  # Perguntas por cada jogo

    def __init__(self):
        """Inicializa o gestor do quiz com a conexão à BD."""
        self.bd = BaseDeDados()
        self.perguntas_usadas = []  # IDs das perguntas já usadas

    # ──────────────────────────────────────────────────────────
    # OPERAÇÕES CRUD
    # ──────────────────────────────────────────────────────────
    def registar_pergunta(self) -> None:
        """
        Regista uma nova pergunta na base de dados.
        Solicita todos os campos ao utilizador.
        """
        print("\n╔══════════════════════════════════════════════════════╗")
        print("║          REGISTAR NOVA PERGUNTA                     ║")
        print("╚══════════════════════════════════════════════════════╝")

        # Recolher dados da nova pergunta
        categorias = ["Ciência", "História", "Geografia",
                       "Tecnologia", "Cultura", "Desporto"]
        print("\n  Categorias disponíveis:")
        for i, cat in enumerate(categorias, 1):
            print(f"    {i}. {cat}")
        print(f"    {len(categorias) + 1}. Outra (escrever)")

        try:
            escolha_cat = int(input("\n  Escolha a categoria (número): "))
            if 1 <= escolha_cat <= len(categorias):
                categoria = categorias[escolha_cat - 1]
            else:
                categoria = input("  Escreva a categoria: ").strip()
        except ValueError:
            categoria = input("  Escreva a categoria: ").strip()

        pergunta_texto = input("\n  Escreva a pergunta: ").strip()
        opcao_a = input("  Opção A: ").strip()
        opcao_b = input("  Opção B: ").strip()
        opcao_c = input("  Opção C: ").strip()
        opcao_d = input("  Opção D: ").strip()

        resposta = ""
        while resposta not in ['A', 'B', 'C', 'D']:
            resposta = input("  Resposta correta (A/B/C/D): ").strip().upper()

        dificuldades = ['facil', 'medio', 'dificil']
        print("\n  Dificuldade: 1-Fácil  2-Médio  3-Difícil")
        try:
            dif_escolha = int(input("  Escolha (1-3): "))
            dificuldade = dificuldades[dif_escolha - 1]
        except (ValueError, IndexError):
            dificuldade = 'medio'

        # Inserir na base de dados
        if not self.bd.conectar():
            return

        query = """
            INSERT INTO perguntas
            (categoria, pergunta, opcao_a, opcao_b, opcao_c,
             opcao_d, resposta_correta, dificuldade)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (categoria, pergunta_texto, opcao_a, opcao_b,
                  opcao_c, opcao_d, resposta, dificuldade)

        if self.bd.executar(query, params):
            print("\n  ✅ Pergunta registada com sucesso!")
        else:
            print("\n  ❌ Erro ao registar a pergunta.")

        self.bd.desconectar()

    def listar_perguntas(self) -> None:
        """Lista todas as perguntas existentes na base de dados."""
        print("\n╔══════════════════════════════════════════════════════╗")
        print("║          LISTAR PERGUNTAS                           ║")
        print("╚══════════════════════════════════════════════════════╝")

        if not self.bd.conectar():
            return

        resultados = self.bd.consultar(
            "SELECT id, categoria, pergunta, resposta_correta, "
            "dificuldade FROM perguntas ORDER BY categoria, id"
        )
        self.bd.desconectar()

        if not resultados:
            print("\n  Nenhuma pergunta encontrada na base de dados.")
            return

        categoria_atual = ""
        for r in resultados:
            if r['categoria'] != categoria_atual:
                categoria_atual = r['categoria']
                print(f"\n  📂 {categoria_atual}")
                print(f"  {'─' * 50}")
            print(f"    ID:{r['id']:>3} | [{r['dificuldade'].upper():>7}] "
                  f"| Resp: {r['resposta_correta']} | "
                  f"{r['pergunta'][:45]}...")

        print(f"\n  Total: {len(resultados)} perguntas")

    def eliminar_pergunta(self) -> None:
        """Elimina uma pergunta da base de dados pelo seu ID."""
        print("\n╔══════════════════════════════════════════════════════╗")
        print("║          ELIMINAR PERGUNTA                          ║")
        print("╚══════════════════════════════════════════════════════╝")

        # Primeiro, mostrar as perguntas
        self.listar_perguntas()

        try:
            id_pergunta = int(input(
                "\n  Introduza o ID da pergunta a eliminar (0 para cancelar): "
            ))
        except ValueError:
            print("  ❌ ID inválido.")
            return

        if id_pergunta == 0:
            print("  Operação cancelada.")
            return

        if not self.bd.conectar():
            return

        # Verificar se a pergunta existe
        resultado = self.bd.consultar(
            "SELECT pergunta FROM perguntas WHERE id = %s",
            (id_pergunta,)
        )

        if not resultado:
            print(f"\n  ❌ Pergunta com ID {id_pergunta} não encontrada.")
            self.bd.desconectar()
            return

        # Confirmar eliminação
        print(f"\n  Pergunta: {resultado[0]['pergunta']}")
        confirmacao = input("  Tem certeza que deseja eliminar? (S/N): ")

        if confirmacao.upper() == 'S':
            if self.bd.executar(
                "DELETE FROM perguntas WHERE id = %s",
                (id_pergunta,)
            ):
                print("  ✅ Pergunta eliminada com sucesso!")
            else:
                print("  ❌ Erro ao eliminar a pergunta.")
        else:
            print("  Operação cancelada.")

        self.bd.desconectar()

    # ──────────────────────────────────────────────────────────
    # SELEÇÃO ALEATÓRIA DE PERGUNTAS (NÃO REPETITIVAS)
    # ──────────────────────────────────────────────────────────
    def obter_perguntas_aleatorias(self, quantidade: int) -> list:
        """
        Obtém perguntas aleatórias da BD, garantindo que não se repetem.

        Utiliza ORDER BY RAND() do MySQL para aleatoriedade e
        exclui perguntas já usadas na sessão atual usando NOT IN.

        Args:
            quantidade: Número de perguntas desejadas.

        Returns:
            Lista de objetos Pergunta selecionados aleatoriamente.
        """
        if not self.bd.conectar():
            return []

        # Construir query excluindo perguntas já usadas
        if self.perguntas_usadas:
            placeholders = ', '.join(['%s'] * len(self.perguntas_usadas))
            query = f"""
                SELECT * FROM perguntas
                WHERE id NOT IN ({placeholders})
                ORDER BY RAND()
                LIMIT %s
            """
            params = tuple(self.perguntas_usadas) + (quantidade,)
        else:
            query = "SELECT * FROM perguntas ORDER BY RAND() LIMIT %s"
            params = (quantidade,)

        resultados = self.bd.consultar(query, params)
        self.bd.desconectar()

        # Converter resultados em objetos Pergunta (dataclass)
        perguntas = []
        for r in resultados:
            p = Pergunta(
                id=r['id'],
                categoria=r['categoria'],
                pergunta=r['pergunta'],
                opcao_a=r['opcao_a'],
                opcao_b=r['opcao_b'],
                opcao_c=r['opcao_c'],
                opcao_d=r['opcao_d'],
                resposta_correta=r['resposta_correta'],
                dificuldade=r['dificuldade'],
                data_criacao=r.get('data_criacao')
            )
            perguntas.append(p)
            self.perguntas_usadas.append(p.id)

        return perguntas

    # ──────────────────────────────────────────────────────────
    # AVALIAÇÃO E CLASSIFICAÇÃO
    # ──────────────────────────────────────────────────────────
    def calcular_classificacao(self, corretas: int, total: int) -> str:
        """
        Calcula a classificação do jogador com base na percentagem.

        Args:
            corretas: Número de respostas corretas.
            total: Número total de perguntas.

        Returns:
            String com a classificação e mensagem.
        """
        if total == 0:
            return "Sem perguntas respondidas."

        percentagem = (corretas / total) * 100

        for limite, mensagem in self.CLASSIFICACOES:
            if percentagem >= limite:
                return mensagem

        return self.CLASSIFICACOES[-1][1]

    def mostrar_resultado_final(self, corretas: int, total: int,
                                 tempo_total: float) -> None:
        """Apresenta o resultado final do jogo com estatísticas."""
        percentagem = (corretas / total) * 100 if total > 0 else 0
        classificacao = self.calcular_classificacao(corretas, total)

        # Calcular nota de 0 a 20 (sistema português)
        nota = round(percentagem * 20 / 100, 1)

        print("\n")
        print("╔══════════════════════════════════════════════════════╗")
        print("║              RESULTADO FINAL                        ║")
        print("╠══════════════════════════════════════════════════════╣")
        print(f"║  Respostas Corretas : {corretas}/{total}"
              f"{' ' * (30 - len(f'{corretas}/{total}'))}║")
        print(f"║  Percentagem        : {percentagem:.1f}%"
              f"{' ' * (30 - len(f'{percentagem:.1f}%'))}║")
        print(f"║  Nota (0-20)        : {nota}/20"
              f"{' ' * (30 - len(f'{nota}/20'))}║")
        print(f"║  Tempo Total        : {tempo_total:.1f} segundos"
              f"{' ' * (30 - len(f'{tempo_total:.1f} segundos'))}║")
        print("╠══════════════════════════════════════════════════════╣")
        print(f"║  Classificação: {classificacao}"
              f"{' ' * max(0, 35 - len(classificacao))}║")
        print("╚══════════════════════════════════════════════════════╝")

        # Barra de progresso visual
        barra_len = 40
        preenchido = int(barra_len * percentagem / 100)
        barra = '█' * preenchido + '░' * (barra_len - preenchido)
        print(f"\n  Desempenho: [{barra}] {percentagem:.1f}%")

    # ──────────────────────────────────────────────────────────
    # JOGO PRINCIPAL
    # ──────────────────────────────────────────────────────────
    def jogar(self) -> None:
        """
        Executa o ciclo principal do jogo de quiz.
        Seleciona perguntas aleatórias, recolhe respostas,
        e apresenta a avaliação final.
        """
        print("\n╔══════════════════════════════════════════════════════╗")
        print("║            🎮 INICIAR JOGO DE QUIZ                  ║")
        print("╚══════════════════════════════════════════════════════╝")

        nome_jogador = input("\n  Qual é o seu nome? ").strip()
        if not nome_jogador:
            nome_jogador = "Jogador"

        print(f"\n  Bem-vindo(a), {nome_jogador}! Vamos começar...")
        print(f"  Serão apresentadas {self.NUM_PERGUNTAS_JOGO} perguntas.")
        print("  Responda com a letra correta (A, B, C ou D).")
        input("\n  Prima ENTER para começar...")

        # Reiniciar perguntas usadas para novo jogo
        self.perguntas_usadas.clear()

        # Obter perguntas aleatórias
        perguntas = self.obter_perguntas_aleatorias(self.NUM_PERGUNTAS_JOGO)

        if not perguntas:
            print("\n  ❌ Não há perguntas suficientes na base de dados.")
            print("  Por favor, adicione perguntas primeiro.")
            return

        if len(perguntas) < self.NUM_PERGUNTAS_JOGO:
            print(f"\n  ⚠ Apenas {len(perguntas)} perguntas disponíveis.")

        # Variáveis do jogo
        corretas = 0
        total = len(perguntas)
        import time
        inicio = time.time()

        # Ciclo do jogo - apresentar cada pergunta
        for i, pergunta in enumerate(perguntas, 1):
            pergunta.mostrar(i)

            # Recolher resposta válida
            resposta = ""
            while resposta not in ['A', 'B', 'C', 'D']:
                resposta = input("  Sua resposta (A/B/C/D): ").strip().upper()
                if resposta not in ['A', 'B', 'C', 'D']:
                    print("  ⚠ Resposta inválida! Use A, B, C ou D.")

            # Verificar resposta
            if pergunta.verificar_resposta(resposta):
                corretas += 1
                print("  ✅ Correto! Muito bem!")
            else:
                print(f"  ❌ Errado! A resposta correta era: "
                      f"{pergunta.resposta_correta}) "
                      f"{pergunta.obter_resposta_completa()}")

        fim = time.time()
        tempo_total = fim - inicio

        # Mostrar resultado final
        self.mostrar_resultado_final(corretas, total, tempo_total)

        print(f"\n  Obrigado por jogar, {nome_jogador}! 🎉")

    # ──────────────────────────────────────────────────────────
    # ESTATÍSTICAS DA BASE DE DADOS
    # ──────────────────────────────────────────────────────────
    def mostrar_estatisticas(self) -> None:
        """Mostra estatísticas sobre as perguntas na base de dados."""
        print("\n╔══════════════════════════════════════════════════════╗")
        print("║          ESTATÍSTICAS DA BASE DE DADOS              ║")
        print("╚══════════════════════════════════════════════════════╝")

        if not self.bd.conectar():
            return

        # Total de perguntas
        total = self.bd.consultar("SELECT COUNT(*) AS total FROM perguntas")
        print(f"\n  📊 Total de perguntas: {total[0]['total']}")

        # Por categoria
        por_categoria = self.bd.consultar(
            "SELECT categoria, COUNT(*) AS qtd FROM perguntas "
            "GROUP BY categoria ORDER BY qtd DESC"
        )
        print("\n  📂 Por Categoria:")
        for cat in por_categoria:
            barra = '█' * cat['qtd']
            print(f"    {cat['categoria']:>12}: {barra} ({cat['qtd']})")

        # Por dificuldade
        por_dificuldade = self.bd.consultar(
            "SELECT dificuldade, COUNT(*) AS qtd FROM perguntas "
            "GROUP BY dificuldade ORDER BY FIELD(dificuldade,"
            "'facil','medio','dificil')"
        )
        print("\n  📈 Por Dificuldade:")
        for dif in por_dificuldade:
            barra = '█' * dif['qtd']
            print(f"    {dif['dificuldade'].upper():>10}: {barra} ({dif['qtd']})")

        self.bd.desconectar()


# ══════════════════════════════════════════════════════════════
# MENU PRINCIPAL E PONTO DE ENTRADA
# ══════════════════════════════════════════════════════════════
def limpar_ecra():
    """Limpa o ecrã do terminal."""
    os.system('cls' if os.name == 'nt' else 'clear')


def mostrar_menu():
    """Apresenta o menu principal do programa."""
    print("\n")
    print("╔══════════════════════════════════════════════════════╗")
    print("║       🧠 JOGO DE TESTE DE CONHECIMENTOS 🧠          ║")
    print("╠══════════════════════════════════════════════════════╣")
    print("║                                                      ║")
    print("║   1. 🎮 Jogar Quiz                                   ║")
    print("║   2. ➕ Registar Nova Pergunta                       ║")
    print("║   3. 📋 Listar Perguntas                             ║")
    print("║   4. 🗑️  Eliminar Pergunta                           ║")
    print("║   5. 📊 Estatísticas                                 ║")
    print("║   0. 🚪 Sair                                         ║")
    print("║                                                      ║")
    print("╚══════════════════════════════════════════════════════╝")


def main():
    """Função principal - ponto de entrada do programa."""
    gestor = GestorQuiz()

    # Testar conexão inicial
    print("\n  🔄 A testar conexão com a base de dados (Laragon/MySQL)...")
    if gestor.bd.conectar():
        print("  ✅ Conexão estabelecida com sucesso!")
        gestor.bd.desconectar()
    else:
        print("  ❌ Não foi possível conectar à base de dados.")
        print("  Verifique se o Laragon está ativo com o MySQL a correr.")
        print("  Configuração: host=localhost, user=root, password=admin")
        sys.exit(1)

    while True:
        mostrar_menu()

        try:
            opcao = input("\n  Escolha uma opção: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n  👋 Até à próxima!")
            break

        if opcao == '1':
            gestor.jogar()
        elif opcao == '2':
            gestor.registar_pergunta()
        elif opcao == '3':
            gestor.listar_perguntas()
        elif opcao == '4':
            gestor.eliminar_pergunta()
        elif opcao == '5':
            gestor.mostrar_estatisticas()
        elif opcao == '0':
            print("\n  👋 Obrigado por jogar! Até à próxima!")
            break
        else:
            print("\n  ⚠ Opção inválida. Tente novamente.")

        input("\n  Prima ENTER para continuar...")


# Ponto de entrada do programa
if __name__ == "__main__":
    main()
