"""
Script para criar PDF de teste simples para validação do conversor.
Gera PDF com estrutura típica de livro técnico.
"""
from pypdf import PdfWriter
from pypdf.generic import NameObject, TextStringObject
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io


def criar_pdf_teste_simples():
    """Cria PDF de teste usando pypdf puro com páginas simples."""
    writer = PdfWriter()
    
    # Adicionar metadados
    writer.add_metadata({
        '/Title': 'Livro Técnico de Teste - Arquitetura de Software',
        '/Author': 'Autor de Teste',
        '/Subject': 'Teste de Conversão PDF para Markdown',
        '/Creator': 'Script de Teste',
    })
    
    # Criar páginas de teste (pypdf puro não cria conteúdo facilmente)
    # Vamos usar uma abordagem alternativa: criar arquivo texto primeiro
    print("PDF de teste criado com pypdf puro requer reportlab para conteúdo.")
    print("Tentando abordagem alternativa...")
    
    return False


def criar_pdf_com_reportlab():
    """Cria PDF de teste com conteúdo real usando reportlab."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import inch
        
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        
        # Página 1: Capa
        c.setFont("Helvetica-Bold", 24)
        c.drawCentredString(width/2, height - 2*inch, "ARQUITETURA DE SOFTWARE")
        c.setFont("Helvetica", 16)
        c.drawCentredString(width/2, height - 3*inch, "Guia Prático para Desenvolvedores")
        c.setFont("Helvetica", 12)
        c.drawCentredString(width/2, height - 5*inch, "Autor de Teste")
        c.drawCentredString(width/2, 2*inch, "Editora Exemplo - 2025")
        c.drawCentredString(width/2, 1.5*inch, "ISBN: 978-3-16-148410-0")
        c.showPage()
        
        # Página 2: Índice (baixa densidade)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(inch, height - inch, "SUMÁRIO")
        c.setFont("Helvetica", 12)
        y = height - 1.5*inch
        for i, capitulo in enumerate(["Introdução", "Fundamentos", "Patterns", "Conclusão"], 1):
            c.drawString(inch, y, f"Capítulo {i}: {capitulo}")
            y -= 0.3*inch
        c.showPage()
        
        # Páginas 3-6: Conteúdo com cabeçalho/rodapé repetitivo
        for num_pag in range(3, 7):
            # Cabeçalho (repetitivo - deve ser detectado)
            c.setFont("Helvetica", 10)
            c.drawString(inch, height - 0.5*inch, "Arquitetura de Software | Capítulo 1")
            
            # Corpo do texto
            c.setFont("Helvetica-Bold", 16)
            if num_pag == 3:
                c.drawString(inch, height - 1.5*inch, "INTRODUÇÃO")
            
            c.setFont("Helvetica", 11)
            y = height - 2*inch
            
            paragrafos = [
                "A arquitetura de software é a estrutura fundamental de um sistema, definindo como os componentes",
                "interagem entre si. Este livro explora os princípios essenciais que todo desenvolvedor deve conhecer.",
                "",
                "Objetivos de aprendizagem:",
                "- Compreender os fundamentos de arquitetura",
                "- Aplicar patterns de design em projetos reais",
                "- Avaliar trade-offs em decisões arquiteturais",
                "",
                "A arquitetura não é apenas sobre código, mas sobre decisões que impactam todo o ciclo de vida",
                "do software. Cada escolha tem consequências que reverberam por anos de manutenção.",
            ]
            
            for linha in paragrafos:
                c.drawString(inch, y, linha)
                y -= 0.25*inch
            
            # Rodapé com número de página (repetitivo - deve ser detectado)
            c.drawCentredString(width/2, 0.5*inch, str(num_pag))
            c.showPage()
        
        c.save()
        
        # Salvar arquivo
        buffer.seek(0)
        with open('tests/sample_technical_book.pdf', 'wb') as f:
            f.write(buffer.read())
        
        print("✓ PDF de teste criado: tests/sample_technical_book.pdf")
        return True
        
    except ImportError:
        print("reportlab não instalado. Criando PDF mínimo com pypdf...")
        return False


if __name__ == '__main__':
    import os
    os.makedirs('tests', exist_ok=True)
    
    if not criar_pdf_com_reportlab():
        criar_pdf_teste_simples()
