from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from time import sleep
import pandas as pd

# 1° Acessar o site da Olx na categoria de celulares
driver = webdriver.Chrome()
driver.get("https://www.olx.com.br/estado-sp?q=celular")

dados = []

pagina_atual = 1
max_pagina = 5

while pagina_atual <= max_pagina:
    print(f"Coletando dados da pagina {pagina_atual}")

    # Espera carregar os produtos da página atual em até 10 segundos
    wait = WebDriverWait(driver, 10)
    try:
        wait.until(EC.presence_of_element_located((By.XPATH, "//h2[contains(@class, 'olx-adcard__title')]")))
    except TimeoutException:
        print('A pagina demorou muito para carregar ou não há mais produtos')
        break

# 2° Conseguir acessar nome, valores e região de cada produto
    produtos = driver.find_elements(By.XPATH, "//h2[@class='typo-body-large olx-adcard__title font-semibold']")
    precos = driver.find_elements(By.XPATH, "//h3[@class='typo-body-large olx-adcard__price font-semibold']")
    links_anuncios = driver.find_elements(By.XPATH, "//a[@class='olx-adcard__link']")
    # regioes = driver.find_elements(By.XPATH, "//p[@class='typo-caption olx-adcard__location'")

    # 3° Tabelar essas informações em uma planilha

    for produto, preco, link in zip(produtos, precos, links_anuncios):
        try:
            if not produto or not preco:
                continue
            url_anuncio = link.get_attribute('href')
            dados.append([produto.text, preco.text, url_anuncio])

        except Exception as e:
            print(f"Erro no item {produto}: {e}")

    if pagina_atual <= max_pagina:
        #Ir para próxima pagina
        try:
            pagina_atual += 1
            next_button = driver.find_element(By.XPATH, f"//a[@href='https://www.olx.com.br/estado-sp?q=celular&o={pagina_atual}']")
            driver.execute_script("arguments[0].scrollIntoView();", next_button)

            next_button.click()
            sleep(3)
        except NoSuchElementException:
            print("Chegamos a última página disponível")
            break
        except Exception as e:
            print(f"Ocorreu um erro ao tentar mudar de página: {e}")

# Fechar página web
driver.quit()

df = pd.DataFrame(dados, columns=['Produto', 'Preços', 'Link'])
df['Preços'] = (
    df['Preços']
    .str.replace('R$', '', regex=False)
    .str.replace('.', '', regex=False)
    .str.replace(',', '', regex=False)
    .str.strip()
)

df['Preços'] = pd.to_numeric(df['Preços'], errors='coerce')

df.to_excel('olx_produtos.xlsx', index=False)

print('planilha gerada com sucesso!')
