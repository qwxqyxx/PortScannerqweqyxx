import socket
import sys
import threading
from datetime import datetime
from queue import Queue
from colorama import Fore, Style, init

# Renklendirmeyi başlat
init(autoreset=True)

# Global değişkenler ve kilit mekanizması (Ekran çıktılarının karışmaması için)
print_lock = threading.Lock()
open_ports = []

def scan_port(target_host, port):
    """Belirtilen portun açık olup olmadığını kontrol eder."""
    try:
        # AF_INET: IPv4, SOCK_STREAM: TCP bağlantısı
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # 1 saniyelik zaman aşımı (Hız ve doğruluk dengesi için)
        s.settimeout(1.0)

        # Bağlantı başarılıysa port açıktır (connect_ex 0 döner)
        result = s.connect_ex((target_host, port))

        if result == 0:
            with print_lock:
                # Bilinen bir servis olup olmadığını kontrol et
                try:
                    service_name = socket.getservbyport(port, 'tcp')
                except:
                    service_name = "Bilinmeyen Servis"

                print(f"{Fore.GREEN}[+] Port {port:5} Açık ({service_name})")
                open_ports.append((port, service_name))
        s.close()
    except Exception:
        pass

def threader(target_host, queue, progress, total_ports):
    """Kuyruktan port numaralarını alıp tarama fonksiyonuna gönderir."""
    while True:
        port = queue.get()
        if port is None:
            break
        scan_port(target_host, port)

        # İlerleme durumunu güncelle
        with print_lock:
            progress['current'] += 1
            percent = (progress['current'] / total_ports) * 100
            # Her 500 portta bir veya tamamlandığında ilerlemeyi yazdır
            if progress['current'] % 500 == 0 or progress['current'] == total_ports:
                sys.stdout.write(f"\r{Fore.YELLOW}[*] Tarama İlerlemesi: %{percent:.1f} ({progress['current']}/{total_ports})")
                sys.stdout.flush()

        queue.task_done()

def main():
    print(f"{Fore.CYAN}="*50)
    print(f"{Fore.CYAN}   Gelişmiş Çoklu Kanallı (Multithreaded) Port Tarayıcı")
    print(f"{Fore.CYAN}="*50)

    # Kullanıcıdan hedef alma
    target = input(f"{Fore.BLUE}[?] Hedef IP veya Domain girin (Örn: 127.0.0.1): ")

    try:
        target_ip = socket.gethostbyname(target)
    except socket.gaierror:
        print(f"\n{Fore.RED}[!] Hata: Domain adı çözümlenemedi.")
        sys.exit()

    print(f"\n{Fore.YELLOW}[*] {target_ip} adresi taranıyor...")
    print(f"{Fore.YELLOW}[*] Tarama başlangıcı: {str(datetime.now().strftime('%H:%M:%S'))}")
    print(f"{Fore.YELLOW}[*] Toplam 65535 port taranacak. Lütfen bekleyin...\n")

    # İş parçacığı (Thread) sayısını belirleme (Hızlı tarama için 200 idealdir)
    thread_count = 200
    queue = Queue()
    progress = {'current': 0}
    total_ports = 65535

    # Kuyruğa 1'den 65535'e kadar tüm portları ekle
    for port in range(1, total_ports + 1):
        queue.put(port)

    # Thread'leri oluştur ve başlat
    threads = []
    for _ in range(thread_count):
        t = threading.Thread(target=threader, args=(target_ip, queue, progress, total_ports))
        t.daemon = True
        t.start()
        threads.append(t)

    # Tüm portların işlenmesini bekle
    queue.join()

    # Thread'leri durdurmak için sinyal gönder
    for _ in range(thread_count):
        queue.put(None)
    for t in threads:
        t.join()

    # Sonuç Raporu
    print(f"\n\n{Fore.CYAN}="*50)
    print(f"{Fore.CYAN}   TARAMA SONUÇLARI")
    print(f"{Fore.CYAN}="*50)

    if open_ports:
        # Port numarasına göre sırala
        open_ports.sort()
        for port, service in open_ports:
            print(f"{Fore.GREEN}[+] PORT: {port:<5} | SERVİS: {service}")
    else:
        print(f"{Fore.RED}[-] Hiç açık port bulunamadı veya hedef bağlantıyı engelliyor.")

    print(f"\n{Fore.YELLOW}[*] Tarama bitti.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Fore.RED}[!] İşlem kullanıcı tarafından iptal edildi (Ctrl+C). Exiting...")
        sys.exit()
