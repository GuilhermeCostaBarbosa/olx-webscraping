from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.options import Options
from time import sleep
from tqdm import tqdm
import pandas as pd
import customtkinter as ctk
from tkinter import messagebox

class OlxScrapper:
    def __init__(self):
        chrome_options = Options()
        chrome_options.add_argument('--log-level=3')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])

        self.driver = webdriver.Chrome(options=chrome_options)
        self.dados = []
        self.pbar = tqdm(total=len(self.dados), position=0, leave=True)

    def iniciar_busca(self, termo, estado, max_paginas):
        """Método principal que coordena a navegação"""
        print(f"Iniciando busca por '{termo}', no estado '{estado}'...")

        for pagina in range(1, max_paginas + 1):
            url = f"https://www.olx.com.br/estado-{estado}?q={termo}&o={pagina}"
            self.driver.get(url)

            if not self._aguardar_carregamento():
                break

            print(f"Coletando dados da página {pagina}")
            self._extrair_dados_pagina()
            sleep(2)
        self.driver.quit()
        self._gerar_planilha()

    def _aguardar_carregamento(self):
        """Método interno para esperar a página carregar para rodar script"""
        try:
            wait = WebDriverWait(self.driver, 10)
            wait.until(EC.presence_of_element_located((By.XPATH, "//h2[contains(@class, 'olx-adcard__title')]")))
            return True
        except TimeoutException as e:
            print(f"A pagina demorou para carregar: {e}")
            return False
        
    def _extrair_dados_pagina(self):
        """Coleta os elementos buscados na página atual"""
        produtos = self.driver.find_elements(By.XPATH, "//h2[@class='typo-body-large olx-adcard__title font-semibold']")
        precos = self.driver.find_elements(By.XPATH, "//h3[@class='typo-body-large olx-adcard__price font-semibold']")
        links_anuncios = self.driver.find_elements(By.XPATH, "//a[@class='olx-adcard__link']")

        for produto, preco, link in zip(produtos, precos, links_anuncios):
            try:
                self.pbar.update()
                self.dados.append({
                    'Produto': produto.text,
                    'Preços': preco.text,
                    'Links': link.get_attribute('href')
                })
            except Exception as e:
                continue
    
    def _gerar_planilha(self):
        """Prepara os dados e exporta para EXCEL"""
        if not self.dados:
            print("Nenhum dado coletado.")
            return
        
        df = pd.DataFrame(self.dados)

        #Ajustando preços
        df['Preços'] = (
            df['Preços']
            .str.replace("R$ ", "", regex=False)
            .str.replace(".", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.strip()
        )

        df["Preços"] = pd.to_numeric(df["Preços"], errors="coerce")

        df.to_excel('olx_produtos_poo.xlsx', index=False)
        print(f"Planilha emitida com sucesso! {len(df)} itens foram salvos em 'olx.produtos_poo.xlsx'")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("OLX Scraper Pro")
        self.geometry("400x500")
        self.eval('tk::PlaceWindow . center') # Centraliza a janela

        # Título na interface
        self.label_titulo = ctk.CTkLabel(self, text="Busca Automatizada OLX", font=("Arial", 20, "bold"))
        self.label_titulo.pack(pady=20)

        # Campo: Termo de Busca
        self.label_termo = ctk.CTkLabel(self, text="O que deseja buscar?")
        self.label_termo.pack(pady=5)
        self.entry_termo = ctk.CTkEntry(self, placeholder_text="Ex: hb20", width=250)
        self.entry_termo.pack(pady=5)

        # Campo: Estado
        self.label_estado = ctk.CTkLabel(self, text="Estado (ex: sp, rj):")
        self.label_estado.pack(pady=5)
        self.entry_estado = ctk.CTkEntry(self, placeholder_text="sp", width=100)
        self.entry_estado.pack(pady=5)

        self.label_num_pagina = ctk.CTkLabel(self, text="Quantas página devemos considerar?:")
        self.label_num_pagina.pack(pady=5)
        self.entry_num_pagina = ctk.CTkEntry(self, placeholder_text="1", width=100)
        self.entry_num_pagina.pack(pady=5)

        # Botão Iniciar
        self.btn_rodar = ctk.CTkButton(self, text="Iniciar e Gerar Excel", 
                                       command=self.executar_scraping,
                                       fg_color="#F28100", hover_color="#E07000") # Cores da OLX
        self.btn_rodar.pack(pady=30)

    def executar_scraping(self):
        termo = self.entry_termo.get()
        estado = self.entry_estado.get()

        try:
            num_paginas = int(self.entry_num_pagina.get())
        except ValueError:
            num_paginas = 1

        if not termo or not estado:
            messagebox.showwarning("Atenção", "Preencha todos os campos!")
            return
        
        self.btn_rodar.configure(state="disabled", text="Extraindo dados...")
        self.update()

        try:
            # Instancia e roda o Scraper
            scrap = OlxScrapper() 
            scrap.iniciar_busca(termo=termo, estado=estado, max_paginas=num_paginas)
            
            # Aviso de sucesso
            messagebox.showinfo("Sucesso", f"Planilha para '{termo}' gerada com sucesso!")
            
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro: {str(e)}")
        finally:
            self.btn_rodar.configure(state="normal", text="Iniciar e Gerar Excel")

# O ÚNICO bloco de execução deve ser este:
if __name__ == "__main__":
    app = App()
    app.mainloop()