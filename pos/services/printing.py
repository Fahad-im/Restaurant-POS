
import win32ui
import win32print



def _print_text(title,lines):
    hdc = None
    try:
        printer_name = win32print.GetDefaultPrinter()

        hdc = win32ui.CreateDC()
        hdc.CreatePrinterDC(printer_name)

        
        font = win32ui.CreateFont({
            "name": "Courier New",
            "height": 20,   
            "weight": 400,
        })
        hdc.SelectObject(font)

        hdc.StartDoc(title)
        hdc.StartPage()

        y = 100  
        for line in lines:
            hdc.TextOut(10, y, line)
            y += 30  

        hdc.EndPage()
        hdc.EndDoc()

    except Exception as e:
        print("Printer error:", e)

    finally:
        if hdc:
            hdc.DeleteDC()
         

def print_kot_text(text):
    lines=text.split("\n")
    _print_text("KOT",lines)

def print_bill_text(lines):
    _print_text("BILL",lines)