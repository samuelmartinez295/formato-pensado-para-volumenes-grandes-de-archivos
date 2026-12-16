// ccb.exe - Formato CCB v1 (Copia por fragmentos). Especificación: docs/ESPECIFICACION.md
// Se compila con Compilar.ps1 (csc.exe de Windows, C# 5, .NET Framework 4.5+).
//
//   ccb crear <base> [--nivel rapido|normal|maximo] [--parte MB] [--hilos N] [--desde "aaaa-MM-dd HH:mm:ss"]
//                    [--excluir patrón]... -C <carpeta> <elemento> [-C <carpeta> <elemento>]...
//   ccb extraer <parte o índice> <destino> [--no-sobrescribir] [--solo patrón]
//   ccb verificar <parte o índice>
//   ccb listar <parte o índice>
//
// Salida (UTF-8, una línea por evento): "A ruta" archivo guardado, "D ruta" carpeta, "X ruta" restaurado,
// "PARTE ruta", "AVISO texto", "ERROR texto", "RESUMEN clave=valor ...".
// Código de salida: 0 correcto, 2 terminado con avisos, 1 error.
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

[assembly: AssemblyTitle("CCB - copia por fragmentos")]
[assembly: AssemblyProduct("Formato CCB (experimental)")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

static class F
{
    public const ushort ARCHIVO = 1, DATOS = 2, REFERENCIA = 3, FIN_ARCHIVO = 4, CARPETA = 5, FIN_COPIA = 255;
    public const byte GUARDADO = 0, DEFLATE = 1;
    public const int CAB_PARTE = 32, CAB_REG = 16, PREFIJO_DATOS = 16;
    public const int MIN_FRAG = 256 * 1024, MAX_FRAG = 4 * 1024 * 1024, MAX_CONTENIDO = MAX_FRAG + 64;
    public const ulong MASCARA = 0xFFFFF00000000000UL;
    public static readonly DateTime Epoca = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc);

    public static string NombreParte(string b, int n) { return b + "." + n.ToString("D3") + ".ccb"; }

    public static void U16(byte[] b, int o, ushort v) { b[o] = (byte)v; b[o + 1] = (byte)(v >> 8); }
    public static void U32(byte[] b, int o, uint v) { for (int i = 0; i < 4; i++) b[o + i] = (byte)(v >> (8 * i)); }
    public static void U64(byte[] b, int o, ulong v) { for (int i = 0; i < 8; i++) b[o + i] = (byte)(v >> (8 * i)); }
    public static ushort L16(byte[] b, int o) { return (ushort)(b[o] | (b[o + 1] << 8)); }
    public static uint L32(byte[] b, int o) { return (uint)(b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)); }
    public static ulong L64(byte[] b, int o) { return L32(b, o) | ((ulong)L32(b, o + 4) << 32); }

    public static long AMs(DateTime d) { return (long)(d.ToUniversalTime() - Epoca).TotalMilliseconds; }
    public static DateTime DeMs(long ms) { return Epoca.AddMilliseconds(ms); }
}

// SHA-256: con csc.exe de .NET Framework se usa CNG (mucho más rápido que SHA256Managed);
// con el SDK de .NET (Linux, macOS, Windows), SHA256.Create() ya usa la implementación nativa del sistema.
static class Sha
{
#if NETCOREAPP
    public static SHA256 Nuevo() { return SHA256.Create(); }
#else
    public static SHA256 Nuevo() { return new SHA256Cng(); }
#endif
}

static class Crc32
{
    static readonly uint[] Tabla = Crear();
    static uint[] Crear()
    {
        uint[] t = new uint[256];
        for (uint i = 0; i < 256; i++)
        {
            uint c = i;
            for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
            t[i] = c;
        }
        return t;
    }
    public static uint Seguir(uint crc, byte[] b, int o, int n)
    {
        uint c = ~crc;
        for (int i = o; i < o + n; i++) c = Tabla[(c ^ b[i]) & 0xFF] ^ (c >> 8);
        return ~c;
    }
    public static uint Registro(byte[] cab, byte[] datos, int o, int n) { return Seguir(Seguir(0, cab, 0, 12), datos, o, n); }
}

static class Tipos
{
    static readonly Dictionary<string, ushort> PorExt = new Dictionary<string, ushort>(StringComparer.OrdinalIgnoreCase);
    static readonly bool[] Comprimible = new bool[256];
    public static readonly string[] Nombres = new string[256];

    static Tipos()
    {
        Cat(0x00, true, "Otro", "");
        Cat(0x01, true, "Texto", "txt csv log json xml html htm md ini cfg conf yml yaml ps1 bat cmd cs js ts py java c cpp h sql css svg reg");
        Cat(0x02, true, "Documento", "doc xls ppt rtf pub vsd wpd");
        Cat(0x03, false, "Documento Office/ODF", "docx xlsx pptx odt ods odp epub");
        Cat(0x04, true, "PDF", "pdf");
        Cat(0x05, true, "Imagen sin comprimir", "bmp tif tiff psd raw cr2 nef arw dng ico");
        Cat(0x06, false, "Imagen comprimida", "jpg jpeg png gif webp heic heif avif jxl");
        Cat(0x07, true, "Audio sin comprimir", "wav aiff aif");
        Cat(0x08, false, "Audio comprimido", "mp3 aac m4a ogg opus flac wma");
        Cat(0x09, false, "Vídeo", "mp4 mkv avi mov wmv webm m4v mpg mpeg");
        Cat(0x0A, false, "Archivo comprimido", "zip 7z rar gz tgz xz zst bz2 cab ccb lz4 jar apk");
        Cat(0x0B, true, "Programa", "exe dll sys msi ocx");
        Cat(0x0C, true, "Base de datos o correo", "db sqlite mdb accdb pst ost dbf sdf");
        Cat(0x0D, true, "Imagen de disco", "iso vhd vhdx vmdk img qcow2");
    }

    static void Cat(int c, bool comp, string nombre, string exts)
    {
        Comprimible[c] = comp; Nombres[c] = nombre;
        string[] l = exts.Split(new char[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
        for (int i = 0; i < l.Length; i++) PorExt[l[i]] = (ushort)((c << 8) | (i + 1));
    }

    public static ushort Clasificar(string nombre)
    {
        string ext = Path.GetExtension(nombre).TrimStart('.');
        ushort t;
        return PorExt.TryGetValue(ext, out t) ? t : (ushort)0;
    }
    public static bool EsComprimible(ushort tipo) { return Comprimible[tipo >> 8]; }
    public static string Nombre(ushort tipo) { return Nombres[tipo >> 8] ?? "Otro"; }
}

static class Salida
{
    static readonly object Cerrojo = new object();
    public static int Avisos;
    public static void Linea(string s) { lock (Cerrojo) { Console.Out.WriteLine(s); } }
    public static void Aviso(string s) { Interlocked.Increment(ref Avisos); Linea("AVISO " + s); }
}

// ------------------------------------------------------------------ escritura

class Bloque
{
    public ushort Clase, Tipo;
    public byte Metodo;
    public byte[] Datos;
    public int Len;
    public byte[] Hash;            // DATOS: SHA-256 del fragmento sin comprimir
    public uint Id;
    public long Desplazamiento;
    public int TamOriginal;
    public string Ruta;            // ARCHIVO / CARPETA: para el índice
    public long Tamano, Mtime;
}

class EntradaIndice
{
    public byte Clase; public ushort Tipo; public int Parte; public long Pos; public long Tamano, Mtime; public string Ruta;
}

class Escritor : IDisposable
{
    readonly string baseRuta;
    readonly long maxParte;
    public readonly byte[] Uuid = Guid.NewGuid().ToByteArray();
    FileStream fs;
    public readonly List<string> Partes = new List<string>();
    public long Ocupado;

    public Escritor(string b, long max) { baseRuta = b; maxParte = max; }

    void NuevaParte()
    {
        if (fs != null) fs.Dispose();
        int n = Partes.Count + 1;
        string ruta = F.NombreParte(baseRuta, n);
        fs = new FileStream(ruta, FileMode.Create, FileAccess.Write, FileShare.Read, 1 << 20);
        Partes.Add(ruta);
        byte[] c = new byte[F.CAB_PARTE];
        c[0] = (byte)'C'; c[1] = (byte)'C'; c[2] = (byte)'B'; c[3] = (byte)'1';
        F.U16(c, 4, 1); F.U16(c, 6, F.CAB_PARTE);
        Buffer.BlockCopy(Uuid, 0, c, 8, 16);
        F.U32(c, 24, (uint)n); F.U32(c, 28, 0);
        fs.Write(c, 0, c.Length);
        Salida.Linea("PARTE " + ruta);
    }

    public void Escribir(ushort clase, ushort tipo, byte metodo, byte[] datos, int len, out int parte, out long pos)
    {
        if (fs == null || (maxParte > 0 && fs.Position + F.CAB_REG + len > maxParte && fs.Position > F.CAB_PARTE)) NuevaParte();
        parte = Partes.Count; pos = fs.Position;
        byte[] h = new byte[F.CAB_REG];
        F.U16(h, 0, clase); F.U16(h, 2, tipo); h[4] = metodo; F.U32(h, 8, (uint)len);
        F.U32(h, 12, Crc32.Registro(h, datos, 0, len));
        fs.Write(h, 0, h.Length);
        fs.Write(datos, 0, len);
        Ocupado += F.CAB_REG + len;
    }

    public void Escribir(ushort clase, ushort tipo, byte[] datos)
    {
        int p; long q; Escribir(clase, tipo, F.GUARDADO, datos, datos.Length, out p, out q);
    }

    // Anota el total de partes en todas las cabeceras
    public void Terminar()
    {
        fs.Dispose(); fs = null;
        byte[] t = new byte[4]; F.U32(t, 0, (uint)Partes.Count);
        foreach (string p in Partes)
            using (FileStream f = new FileStream(p, FileMode.Open, FileAccess.Write)) { f.Position = 28; f.Write(t, 0, 4); }
    }

    public void Dispose() { if (fs != null) { fs.Dispose(); fs = null; } }
}

class Creador
{
    static readonly ulong[] Gear = CrearGear();
    static ulong[] CrearGear()
    {
        ulong[] g = new ulong[256]; ulong x = 0x9E3779B97F4A7C15UL;
        for (int i = 0; i < 256; i++)
        {
            x += 0x9E3779B97F4A7C15UL; ulong z = x;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
            g[i] = z ^ (z >> 31);
        }
        return g;
    }

    public string Base; public long MaxParte; public int Hilos = Environment.ProcessorCount;
    public CompressionLevel Nivel = CompressionLevel.Optimal;
    public DateTime? Desde;
    public List<Regex> Exclusiones = new List<Regex>();
    public List<string[]> Origenes = new List<string[]>();   // { carpeta, elemento }

    BlockingCollection<Task<Bloque>> cola;
    readonly CancellationTokenSource cancelar = new CancellationTokenSource();
    Exception errorEscritor;
    uint ultimoId;
    int archivos, carpetas;
    long original, duplicado;
    readonly List<EntradaIndice> indice = new List<EntradaIndice>();

    public int Ejecutar()
    {
        Escritor esc = new Escritor(Base, MaxParte);
        cola = new BlockingCollection<Task<Bloque>>(Math.Max(4, Hilos * 2));
        Thread hilo = new Thread(delegate () { Escribir(esc); });
        hilo.Start();
        bool ok = false;
        try
        {
            foreach (string[] o in Origenes) Recorrer(o[0], o[1]);
            cola.CompleteAdding();
            hilo.Join();
            if (errorEscritor != null) throw errorEscritor;
            byte[] fin = new byte[32];
            F.U32(fin, 0, (uint)archivos); F.U32(fin, 4, (uint)carpetas);
            F.U64(fin, 8, (ulong)original); F.U64(fin, 16, (ulong)esc.Ocupado); F.U64(fin, 24, (ulong)duplicado);
            esc.Escribir(F.FIN_COPIA, 0, fin);
            esc.Terminar();
            EscribirIndice(esc);
            ok = true;
        }
        catch (OperationCanceledException)
        {
            hilo.Join();
            throw errorEscritor ?? new IOException("Escritura cancelada.");
        }
        finally
        {
            if (!ok)
            {
                if (!cola.IsAddingCompleted) cola.CompleteAdding();
                cancelar.Cancel();
                hilo.Join();
                esc.Dispose();
                foreach (string p in esc.Partes) try { File.Delete(p); } catch { }
                try { File.Delete(Base + ".ccbx"); } catch { }
            }
        }
        long total = 0;
        foreach (string p in esc.Partes) total += new FileInfo(p).Length;
        total += new FileInfo(Base + ".ccbx").Length;
        Salida.Linea(string.Format(CultureInfo.InvariantCulture,
            "RESUMEN archivos={0} carpetas={1} original={2} ocupado={3} duplicado={4} partes={5}",
            archivos, carpetas, original, total, duplicado, esc.Partes.Count));
        return Salida.Avisos > 0 ? 2 : 0;
    }

    void Encolar(Bloque b) { cola.Add(Task.FromResult(b), cancelar.Token); }

    bool Excluido(string nombre)
    {
        foreach (Regex r in Exclusiones) if (r.IsMatch(nombre)) return true;
        return false;
    }

    void Recorrer(string carpeta, string elemento)
    {
        string raiz = elemento == "." ? carpeta : Path.Combine(carpeta, elemento);
        string prefijo = elemento == "." ? "" : elemento.Replace('\\', '/');
        if (File.Exists(raiz)) { Archivo(new FileInfo(raiz), prefijo); return; }
        if (!Directory.Exists(raiz)) { Salida.Aviso(raiz + ": no existe"); return; }
        Stack<KeyValuePair<DirectoryInfo, string>> pila = new Stack<KeyValuePair<DirectoryInfo, string>>();
        pila.Push(new KeyValuePair<DirectoryInfo, string>(new DirectoryInfo(raiz), prefijo));
        while (pila.Count > 0)
        {
            KeyValuePair<DirectoryInfo, string> d = pila.Pop();
            if (d.Value.Length > 0) Carpeta(d.Key, d.Value);
            FileSystemInfo[] hijos;
            try { hijos = d.Key.GetFileSystemInfos(); }
            catch (Exception ex) { Salida.Aviso(d.Key.FullName + ": no se pudo leer la carpeta (" + ex.Message + ")"); continue; }
            Array.Sort(hijos, delegate (FileSystemInfo a, FileSystemInfo b) { return string.Compare(a.Name, b.Name, StringComparison.OrdinalIgnoreCase); });
            List<KeyValuePair<DirectoryInfo, string>> subs = new List<KeyValuePair<DirectoryInfo, string>>();
            foreach (FileSystemInfo h in hijos)
            {
                if (Excluido(h.Name)) continue;
                string ruta = d.Value.Length > 0 ? d.Value + "/" + h.Name : h.Name;
                DirectoryInfo di = h as DirectoryInfo;
                if (di != null)
                {
                    if ((di.Attributes & FileAttributes.ReparsePoint) != 0) continue;
                    subs.Add(new KeyValuePair<DirectoryInfo, string>(di, ruta));
                }
                else
                {
                    FileInfo fi = (FileInfo)h;
                    if (Desde.HasValue && fi.LastWriteTime <= Desde.Value) continue;
                    Archivo(fi, ruta);
                }
            }
            for (int i = subs.Count - 1; i >= 0; i--) pila.Push(subs[i]);
        }
    }

    void Carpeta(DirectoryInfo d, string ruta)
    {
        byte[] r = Encoding.UTF8.GetBytes(ruta);
        byte[] p = new byte[14 + r.Length];
        long mt = F.AMs(d.LastWriteTimeUtc);
        F.U64(p, 0, (ulong)mt); F.U32(p, 8, (uint)d.Attributes); F.U16(p, 12, (ushort)r.Length);
        Buffer.BlockCopy(r, 0, p, 14, r.Length);
        Bloque b = new Bloque(); b.Clase = F.CARPETA; b.Datos = p; b.Len = p.Length; b.Ruta = ruta; b.Mtime = mt;
        Encolar(b);
        carpetas++;
        Salida.Linea("D " + ruta);
    }

    void Archivo(FileInfo fi, string ruta)
    {
        if (Encoding.UTF8.GetByteCount(ruta) > 65535) { Salida.Aviso(ruta + ": ruta demasiado larga"); return; }
        ushort tipo = Tipos.Clasificar(fi.Name);
        bool comp = Tipos.EsComprimible(tipo);
        FileStream fs;
        try { fs = new FileStream(fi.FullName, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 1 << 16, FileOptions.SequentialScan); }
        catch (Exception ex) { Salida.Aviso(ruta + ": no se pudo abrir (" + ex.Message + ")"); return; }
        uint id = ++ultimoId;
        using (fs)
        {
            byte[] r = Encoding.UTF8.GetBytes(ruta);
            byte[] p = new byte[26 + r.Length];
            long mt = F.AMs(fi.LastWriteTimeUtc);
            F.U32(p, 0, id); F.U64(p, 4, (ulong)fi.Length); F.U64(p, 12, (ulong)mt);
            F.U32(p, 20, (uint)fi.Attributes); F.U16(p, 24, (ushort)r.Length);
            Buffer.BlockCopy(r, 0, p, 26, r.Length);
            Bloque ini = new Bloque(); ini.Clase = F.ARCHIVO; ini.Tipo = tipo; ini.Datos = p; ini.Len = p.Length;
            ini.Ruta = ruta; ini.Tamano = fi.Length; ini.Mtime = mt;
            Encolar(ini);

            byte[] buf = new byte[F.MAX_FRAG];
            int lleno = 0; bool fin = false; long pos = 0;
            try
            {
                while (true)
                {
                    while (!fin && lleno < buf.Length)
                    {
                        int n = fs.Read(buf, lleno, buf.Length - lleno);
                        if (n <= 0) fin = true; else lleno += n;
                    }
                    if (lleno == 0) break;
                    int corte = Cortar(buf, lleno);
                    byte[] frag = new byte[corte];
                    Buffer.BlockCopy(buf, 0, frag, 0, corte);
                    Buffer.BlockCopy(buf, corte, buf, 0, lleno - corte);
                    lleno -= corte;
                    long desp = pos; ushort t = tipo; bool c = comp; uint i = id; CompressionLevel nv = Nivel;
                    cola.Add(Task.Run(new Func<Bloque>(delegate () { return Comprimir(frag, t, c, i, desp, nv); })), cancelar.Token);
                    pos += corte;
                    original += corte;
                }
            }
            catch (IOException ex) { Salida.Aviso(ruta + ": lectura interrumpida, guardado incompleto (" + ex.Message + ")"); }

            byte[] q = new byte[36]; F.U32(q, 0, id);
            Bloque fin2 = new Bloque(); fin2.Clase = F.FIN_ARCHIVO; fin2.Tipo = tipo; fin2.Datos = q; fin2.Len = q.Length; fin2.Id = id;
            Encolar(fin2);
        }
        archivos++;
        Salida.Linea("A " + ruta);
    }

    static int Cortar(byte[] b, int n)
    {
        if (n <= F.MIN_FRAG) return n;
        ulong h = 0;
        for (int i = F.MIN_FRAG; i < n; i++)
        {
            h = (h << 1) + Gear[b[i]];
            if ((h & F.MASCARA) == 0) return i + 1;
        }
        return n;
    }

    static Bloque Comprimir(byte[] raw, ushort tipo, bool comp, uint id, long desp, CompressionLevel nivel)
    {
        Bloque b = new Bloque();
        b.Clase = F.DATOS; b.Tipo = tipo; b.Id = id; b.Desplazamiento = desp; b.TamOriginal = raw.Length;
        using (SHA256 sha = Sha.Nuevo()) b.Hash = sha.ComputeHash(raw);
        if (comp)
        {
            MemoryStream ms = new MemoryStream(raw.Length / 2 + 64);
            ms.Write(new byte[F.PREFIJO_DATOS], 0, F.PREFIJO_DATOS);
            using (DeflateStream d = new DeflateStream(ms, nivel, true)) d.Write(raw, 0, raw.Length);
            if (ms.Length - F.PREFIJO_DATOS < raw.Length * 0.97)
            {
                b.Metodo = F.DEFLATE; b.Datos = ms.GetBuffer(); b.Len = (int)ms.Length;
            }
        }
        if (b.Datos == null)
        {
            b.Metodo = F.GUARDADO; b.Datos = new byte[F.PREFIJO_DATOS + raw.Length]; b.Len = b.Datos.Length;
            Buffer.BlockCopy(raw, 0, b.Datos, F.PREFIJO_DATOS, raw.Length);
        }
        F.U32(b.Datos, 0, id); F.U64(b.Datos, 4, (ulong)desp); F.U32(b.Datos, 12, (uint)raw.Length);
        return b;
    }

    // Hilo escritor: recibe los bloques en orden, deduplica y escribe.
    void Escribir(Escritor esc)
    {
        Dictionary<string, KeyValuePair<int, long>> vistos = new Dictionary<string, KeyValuePair<int, long>>();
        SHA256 huella = null;
        try
        {
            foreach (Task<Bloque> t in cola.GetConsumingEnumerable(cancelar.Token))
            {
                Bloque b = t.Result;
                int parte; long pos;
                switch (b.Clase)
                {
                    case F.ARCHIVO:
                    case F.CARPETA:
                        esc.Escribir(b.Clase, b.Tipo, F.GUARDADO, b.Datos, b.Len, out parte, out pos);
                        EntradaIndice e = new EntradaIndice();
                        e.Clase = (byte)b.Clase; e.Tipo = b.Tipo; e.Parte = parte; e.Pos = pos; e.Tamano = b.Tamano; e.Mtime = b.Mtime; e.Ruta = b.Ruta;
                        indice.Add(e);
                        if (b.Clase == F.ARCHIVO) { if (huella != null) huella.Dispose(); huella = Sha.Nuevo(); }
                        break;
                    case F.DATOS:
                        string clave = Convert.ToBase64String(b.Hash);
                        KeyValuePair<int, long> u;
                        if (vistos.TryGetValue(clave, out u))
                        {
                            byte[] r = new byte[28];
                            F.U32(r, 0, b.Id); F.U64(r, 4, (ulong)b.Desplazamiento); F.U32(r, 12, (uint)b.TamOriginal);
                            F.U32(r, 16, (uint)u.Key); F.U64(r, 20, (ulong)u.Value);
                            esc.Escribir(F.REFERENCIA, b.Tipo, r);
                            duplicado += b.TamOriginal;
                        }
                        else
                        {
                            esc.Escribir(F.DATOS, b.Tipo, b.Metodo, b.Datos, b.Len, out parte, out pos);
                            vistos[clave] = new KeyValuePair<int, long>(parte, pos);
                        }
                        huella.TransformBlock(b.Hash, 0, 32, null, 0);
                        break;
                    case F.FIN_ARCHIVO:
                        huella.TransformFinalBlock(new byte[0], 0, 0);
                        Buffer.BlockCopy(huella.Hash, 0, b.Datos, 4, 32);
                        huella.Dispose(); huella = null;
                        esc.Escribir(F.FIN_ARCHIVO, b.Tipo, b.Datos);
                        break;
                }
            }
        }
        catch (OperationCanceledException) { }
        catch (Exception ex)
        {
            AggregateException ag = ex as AggregateException;
            errorEscritor = ag != null ? ag.InnerException : ex;
            cancelar.Cancel();
        }
    }

    void EscribirIndice(Escritor esc)
    {
        MemoryStream cuerpo = new MemoryStream();
        using (DeflateStream d = new DeflateStream(cuerpo, CompressionLevel.Optimal, true))
        {
            foreach (EntradaIndice e in indice)
            {
                byte[] r = Encoding.UTF8.GetBytes(e.Ruta);
                byte[] x = new byte[33 + r.Length];
                x[0] = e.Clase; F.U16(x, 1, e.Tipo); F.U32(x, 3, (uint)e.Parte); F.U64(x, 7, (ulong)e.Pos);
                F.U64(x, 15, (ulong)e.Tamano); F.U64(x, 23, (ulong)e.Mtime); F.U16(x, 31, (ushort)r.Length);
                Buffer.BlockCopy(r, 0, x, 33, r.Length);
                d.Write(x, 0, x.Length);
            }
        }
        byte[] c = cuerpo.ToArray();
        byte[] h = new byte[40];
        h[0] = (byte)'C'; h[1] = (byte)'C'; h[2] = (byte)'B'; h[3] = (byte)'X';
        F.U16(h, 4, 1); F.U16(h, 6, 32); Buffer.BlockCopy(esc.Uuid, 0, h, 8, 16);
        F.U32(h, 24, (uint)esc.Partes.Count); F.U32(h, 28, (uint)indice.Count);
        F.U32(h, 32, (uint)c.Length); F.U32(h, 36, Crc32.Seguir(0, c, 0, c.Length));
        using (FileStream f = new FileStream(Base + ".ccbx", FileMode.Create))
        {
            f.Write(h, 0, h.Length); f.Write(c, 0, c.Length);
        }
    }
}

// ------------------------------------------------------------------ lectura

class Registro
{
    public ushort Clase, Tipo; public byte Metodo; public byte[] Datos; public bool CrcOk; public int Parte; public long Pos;
}

class Lector : IDisposable
{
    public string Base;
    public byte[] Uuid;
    public int Total;
    public readonly Dictionary<int, string> Partes = new Dictionary<int, string>();
    readonly Dictionary<int, FileStream> abiertos = new Dictionary<int, FileStream>();

    public static string BaseDe(string ruta)
    {
        ruta = Path.GetFullPath(ruta);
        if (ruta.EndsWith(".ccbx", StringComparison.OrdinalIgnoreCase)) return ruta.Substring(0, ruta.Length - 5);
        Match m = Regex.Match(ruta, @"^(.*)\.\d{3,}\.ccb$", RegexOptions.IgnoreCase);
        if (m.Success) return m.Groups[1].Value;
        throw new ArgumentException("No es una parte .NNN.ccb ni un índice .ccbx: " + ruta);
    }

    public Lector(string cualquiera)
    {
        Base = BaseDe(cualquiera);
        string dir = Path.GetDirectoryName(Base), nombre = Path.GetFileName(Base);
        Regex re = new Regex("^" + Regex.Escape(nombre) + @"\.\d{3,}\.ccb$", RegexOptions.IgnoreCase);
        foreach (string f in Directory.GetFiles(dir))
        {
            if (!re.IsMatch(Path.GetFileName(f))) continue;
            byte[] c = new byte[F.CAB_PARTE];
            using (FileStream s = File.OpenRead(f)) { if (s.Read(c, 0, c.Length) < c.Length) continue; }
            if (c[0] != 'C' || c[1] != 'C' || c[2] != 'B' || c[3] != '1') { Salida.Aviso(f + ": no es una parte CCB válida"); continue; }
            if (F.L16(c, 4) != 1) { Salida.Aviso(f + ": versión del formato no compatible"); continue; }
            byte[] u = new byte[16]; Buffer.BlockCopy(c, 8, u, 0, 16);
            if (Uuid == null) Uuid = u;
            else if (Convert.ToBase64String(u) != Convert.ToBase64String(Uuid)) { Salida.Aviso(f + ": pertenece a otra copia, se ignora"); continue; }
            int n = (int)F.L32(c, 24);
            Partes[n] = f;
            Total = Math.Max(Total, (int)F.L32(c, 28));
        }
        if (Partes.Count == 0) throw new FileNotFoundException("No se encontró ninguna parte de la copia " + Base);
        if (Total == 0) { Salida.Aviso("La copia no se terminó de escribir (total de partes desconocido)"); foreach (int k in Partes.Keys) Total = Math.Max(Total, k); }
        for (int i = 1; i <= Total; i++) if (!Partes.ContainsKey(i)) Salida.Aviso("Falta la parte " + i + " de " + Total + " (" + F.NombreParte(Base, i) + ")");
    }

    FileStream Abrir(int parte)
    {
        FileStream s;
        if (!abiertos.TryGetValue(parte, out s))
        {
            s = new FileStream(Partes[parte], FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20);
            abiertos[parte] = s;
        }
        return s;
    }

    // Lee el registro en (parte, pos). Devuelve null si allí no cabe un registro con cabecera fiable.
    public Registro Leer(int parte, long pos)
    {
        if (!Partes.ContainsKey(parte)) return null;
        FileStream s = Abrir(parte);
        if (pos + F.CAB_REG > s.Length) return null;
        s.Position = pos;
        byte[] h = new byte[F.CAB_REG];
        Completo(s, h, h.Length);
        Registro r = new Registro();
        r.Clase = F.L16(h, 0); r.Tipo = F.L16(h, 2); r.Metodo = h[4]; r.Parte = parte; r.Pos = pos;
        uint len = F.L32(h, 8);
        if (len > F.MAX_CONTENIDO || pos + F.CAB_REG + len > s.Length) return null;
        r.Datos = new byte[len];
        Completo(s, r.Datos, (int)len);
        r.CrcOk = Crc32.Registro(h, r.Datos, 0, r.Datos.Length) == F.L32(h, 12);
        return r;
    }

    public long Longitud(int parte) { return Abrir(parte).Length; }

    static void Completo(Stream s, byte[] b, int n)
    {
        int o = 0;
        while (o < n) { int k = s.Read(b, o, n - o); if (k <= 0) throw new EndOfStreamException(); o += k; }
    }

    public void Dispose() { foreach (FileStream s in abiertos.Values) s.Dispose(); abiertos.Clear(); }

    public List<EntradaIndice> LeerIndice()
    {
        string ruta = Base + ".ccbx";
        if (!File.Exists(ruta)) return null;
        byte[] a = File.ReadAllBytes(ruta);
        if (a.Length < 40 || a[0] != 'C' || a[1] != 'C' || a[2] != 'B' || a[3] != 'X') { Salida.Aviso("El índice no es válido; se leen las partes"); return null; }
        byte[] u = new byte[16]; Buffer.BlockCopy(a, 8, u, 0, 16);
        if (Convert.ToBase64String(u) != Convert.ToBase64String(Uuid)) { Salida.Aviso("El índice es de otra copia; se leen las partes"); return null; }
        int n = (int)F.L32(a, 28), lc = (int)F.L32(a, 32);
        if (40 + lc > a.Length || Crc32.Seguir(0, a, 40, lc) != F.L32(a, 36)) { Salida.Aviso("El índice está dañado; se leen las partes"); return null; }
        byte[] c;
        using (DeflateStream d = new DeflateStream(new MemoryStream(a, 40, lc), CompressionMode.Decompress))
        using (MemoryStream m = new MemoryStream()) { d.CopyTo(m); c = m.ToArray(); }
        List<EntradaIndice> l = new List<EntradaIndice>(n);
        int o = 0;
        for (int i = 0; i < n; i++)
        {
            EntradaIndice e = new EntradaIndice();
            e.Clase = c[o]; e.Tipo = F.L16(c, o + 1); e.Parte = (int)F.L32(c, o + 3); e.Pos = (long)F.L64(c, o + 7);
            e.Tamano = (long)F.L64(c, o + 15); e.Mtime = (long)F.L64(c, o + 23);
            int lr = F.L16(c, o + 31); e.Ruta = Encoding.UTF8.GetString(c, o + 33, lr);
            o += 33 + lr; l.Add(e);
        }
        return l;
    }

    // Recorre todas las partes en orden. Tras un registro con cabecera no fiable salta a la parte siguiente.
    public IEnumerable<Registro> Todos(Action<string> alSaltar)
    {
        for (int p = 1; p <= Total; p++)
        {
            if (!Partes.ContainsKey(p)) { alSaltar("falta la parte " + p); continue; }
            long pos = F.CAB_PARTE, fin = Longitud(p);
            while (pos < fin)
            {
                Registro r = Leer(p, pos);
                if (r == null || (!r.CrcOk && !Plausible(p, pos + F.CAB_REG + (r == null ? 0 : r.Datos.Length), fin)))
                {
                    alSaltar("parte " + p + " dañada a partir de la posición " + pos);
                    break;
                }
                yield return r;
                pos += F.CAB_REG + r.Datos.Length;
            }
        }
    }

    bool Plausible(int parte, long sig, long fin)
    {
        if (sig == fin) return true;
        Registro r = Leer(parte, sig);
        return r != null && (r.Clase >= 1 && r.Clase <= 5 || r.Clase == F.FIN_COPIA) && r.Metodo <= 3;
    }

    public static string ResumenFin(Registro r)
    {
        if (r.Datos.Length < 32) return "";
        return string.Format(CultureInfo.InvariantCulture, "archivos={0} carpetas={1} original={2} ocupado={3} duplicado={4}",
            F.L32(r.Datos, 0), F.L32(r.Datos, 4), F.L64(r.Datos, 8), F.L64(r.Datos, 16), F.L64(r.Datos, 24));
    }
}

class Restaurador
{
    public Lector L;
    public string Destino;           // null = solo verificar
    public bool NoSobrescribir;
    public Regex Solo;
    int restaurados, danados, omitidos, carpetas;

    class Actual
    {
        public uint Id; public string Ruta, Destino; public FileStream S; public SHA256 Huella;
        public bool Saltar, Danado; public long Mtime; public uint Atributos; public long Esperado, Escrito;
    }
    Actual a;
    readonly List<KeyValuePair<string, long>> fechasCarpetas = new List<KeyValuePair<string, long>>();
    readonly HashSet<string> vistos = new HashSet<string>();

    static readonly char[] Invalidos = { '<', '>', ':', '"', '|', '?', '*', '\\' };

    public static string RutaSegura(string ruta)
    {
        if (string.IsNullOrEmpty(ruta) || ruta.StartsWith("/")) return null;
        string[] partes = ruta.Split('/');
        foreach (string p in partes)
        {
            if (p.Length == 0 || p == "." || p == ".." || p.IndexOfAny(Invalidos) >= 0) return null;
            foreach (char c in p) if (c < 32) return null;
        }
        return string.Join(Path.DirectorySeparatorChar.ToString(), partes);
    }

    public int Ejecutar()
    {
        Registro fin = null;
        foreach (Registro r in L.Todos(delegate (string m) { Salida.Aviso(m); if (a != null) a.Danado = true; }))
        {
            if (!r.CrcOk)
            {
                Salida.Aviso("registro dañado (parte " + r.Parte + ", posición " + r.Pos + ")");
                if (a != null) a.Danado = true;
                continue;
            }
            switch (r.Clase)
            {
                case F.CARPETA: Carpeta(r); break;
                case F.ARCHIVO: Empezar(r); break;
                case F.DATOS: case F.REFERENCIA: Datos(r); break;
                case F.FIN_ARCHIVO: Terminar(r); break;
                case F.FIN_COPIA: fin = r; break;
            }
        }
        if (a != null) { a.Danado = true; Cerrar(null); }
        if (Destino != null)
            for (int i = fechasCarpetas.Count - 1; i >= 0; i--)
                try { Directory.SetLastWriteTimeUtc(fechasCarpetas[i].Key, F.DeMs(fechasCarpetas[i].Value)); } catch { }
        if (fin == null) { Salida.Aviso("no se encontró el final de la copia: puede faltar la última parte"); }
        // Archivos que no aparecieron porque su inicio estaba en una parte que falta o está dañada
        List<EntradaIndice> ind = L.LeerIndice();
        if (ind != null)
        {
            int n = 0;
            foreach (EntradaIndice e in ind)
            {
                if (e.Clase != F.ARCHIVO || vistos.Contains(e.Ruta) || (Solo != null && !Solo.IsMatch(e.Ruta))) continue;
                danados++;
                if (++n <= 200) Salida.Aviso(e.Ruta + ": perdido (estaba en una parte que falta o está dañada)");
            }
            if (n > 200) Salida.Aviso("... y " + (n - 200) + " archivos perdidos más");
        }
        else if (fin != null && Solo == null)
        {
            int faltan = (int)F.L32(fin.Datos, 0) - vistos.Count;
            if (faltan > 0) { danados += faltan; Salida.Aviso(faltan + " archivos perdidos (estaban en partes que faltan o están dañadas; sin el índice .ccbx no se conocen sus nombres)"); }
        }
        Salida.Linea(string.Format("RESUMEN {0}={1} carpetas={2} danados={3} omitidos={4}{5}",
            Destino == null ? "correctos" : "restaurados", restaurados, carpetas, danados, omitidos,
            fin != null ? " | copia: " + Lector.ResumenFin(fin) : ""));
        if (danados > 0 || fin == null) return 1;
        return Salida.Avisos > 0 ? 2 : 0;
    }

    void Carpeta(Registro r)
    {
        byte[] d = r.Datos;
        if (d.Length < 14) return;
        long mt = (long)F.L64(d, 0);
        string ruta = Encoding.UTF8.GetString(d, 14, Math.Min(F.L16(d, 12), d.Length - 14));
        if (Solo != null && !Solo.IsMatch(ruta)) return;
        string seg = RutaSegura(ruta);
        if (seg == null) { Salida.Aviso("ruta no válida, se omite: " + ruta); return; }
        carpetas++;
        if (Destino == null) return;
        string full = Path.Combine(Destino, seg);
        Directory.CreateDirectory(full);
        fechasCarpetas.Add(new KeyValuePair<string, long>(full, mt));
    }

    void Empezar(Registro r)
    {
        if (a != null) { a.Danado = true; Cerrar(null); }
        byte[] d = r.Datos;
        if (d.Length < 26) return;
        a = new Actual();
        a.Id = F.L32(d, 0); a.Esperado = (long)F.L64(d, 4); a.Mtime = (long)F.L64(d, 12); a.Atributos = F.L32(d, 20);
        a.Ruta = Encoding.UTF8.GetString(d, 26, Math.Min(F.L16(d, 24), d.Length - 26));
        vistos.Add(a.Ruta);
        a.Huella = Sha.Nuevo();
        if (Solo != null && !Solo.IsMatch(a.Ruta)) { a.Saltar = true; return; }
        string seg = RutaSegura(a.Ruta);
        if (seg == null) { Salida.Aviso("ruta no válida, se omite: " + a.Ruta); a.Saltar = true; return; }
        if (Destino == null) return;
        a.Destino = Path.Combine(Destino, seg);
        if (NoSobrescribir && File.Exists(a.Destino)) { omitidos++; a.Saltar = true; return; }
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(a.Destino));
            if (File.Exists(a.Destino)) File.SetAttributes(a.Destino, FileAttributes.Normal);
            a.S = new FileStream(a.Destino, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20);
        }
        catch (Exception ex) { Salida.Aviso(a.Ruta + ": no se pudo crear (" + ex.Message + ")"); a.Saltar = true; danados++; }
    }

    void Datos(Registro r)
    {
        byte[] d = r.Datos;
        if (a == null || d.Length < 16 || F.L32(d, 0) != a.Id) return;   // fragmento de un archivo cuyo inicio se perdió
        if (a.Saltar) return;
        long desp = (long)F.L64(d, 4); int tam = (int)F.L32(d, 12);
        Registro origen = r;
        if (r.Clase == F.REFERENCIA)
        {
            if (d.Length < 28) { a.Danado = true; return; }
            origen = L.Leer((int)F.L32(d, 16), (long)F.L64(d, 20));
            if (origen == null || !origen.CrcOk || origen.Clase != F.DATOS)
            {
                Salida.Aviso(a.Ruta + ": no se encuentra el fragmento repetido al que apunta");
                a.Danado = true; return;
            }
        }
        byte[] raw;
        try { raw = Descomprimir(origen, tam); }
        catch (Exception ex) { Salida.Aviso(a.Ruta + ": fragmento ilegible (" + ex.Message + ")"); a.Danado = true; return; }
        if (desp != a.Escrito) a.Danado = true;
        a.Huella.TransformBlock(SHA256Hash(raw), 0, 32, null, 0);
        if (a.S != null) { a.S.Position = desp; a.S.Write(raw, 0, raw.Length); }
        a.Escrito = desp + raw.Length;
    }

    static byte[] SHA256Hash(byte[] b) { using (SHA256 s = Sha.Nuevo()) return s.ComputeHash(b); }

    static byte[] Descomprimir(Registro r, int tam)
    {
        byte[] raw = new byte[tam];
        if (r.Metodo == F.GUARDADO)
        {
            if (r.Datos.Length - F.PREFIJO_DATOS != tam) throw new InvalidDataException("tamaño incorrecto");
            Buffer.BlockCopy(r.Datos, F.PREFIJO_DATOS, raw, 0, tam);
            return raw;
        }
        if (r.Metodo != F.DEFLATE) throw new InvalidDataException("método de compresión " + r.Metodo + " no compatible");
        using (DeflateStream d = new DeflateStream(new MemoryStream(r.Datos, F.PREFIJO_DATOS, r.Datos.Length - F.PREFIJO_DATOS), CompressionMode.Decompress))
        {
            int o = 0;
            while (o < tam) { int k = d.Read(raw, o, tam - o); if (k <= 0) break; o += k; }
            if (o != tam || d.ReadByte() != -1) throw new InvalidDataException("tamaño incorrecto");
        }
        return raw;
    }

    void Terminar(Registro r)
    {
        if (a == null || r.Datos.Length < 36 || F.L32(r.Datos, 0) != a.Id) return;
        Cerrar(r.Datos);
    }

    void Cerrar(byte[] fin)
    {
        Actual x = a; a = null;
        if (x.Saltar) { if (x.S != null) x.S.Dispose(); x.Huella.Dispose(); return; }
        bool ok = !x.Danado && fin != null;
        if (ok)
        {
            x.Huella.TransformFinalBlock(new byte[0], 0, 0);
            for (int i = 0; i < 32; i++) if (x.Huella.Hash[i] != fin[4 + i]) { ok = false; break; }
        }
        x.Huella.Dispose();
        if (x.S != null)
        {
            if (ok) x.S.SetLength(x.Escrito);
            x.S.Dispose();
            if (ok)
            {
                try
                {
                    File.SetLastWriteTimeUtc(x.Destino, F.DeMs(x.Mtime));
                    FileAttributes at = (FileAttributes)x.Atributos & (FileAttributes.ReadOnly | FileAttributes.Hidden | FileAttributes.System | FileAttributes.Archive);
                    if (at != 0) File.SetAttributes(x.Destino, at);
                }
                catch { }
            }
            else
            {
                string inc = x.Destino + ".incompleto";
                try { if (File.Exists(inc)) File.Delete(inc); File.Move(x.Destino, inc); } catch { }
            }
        }
        if (ok) { restaurados++; if (Destino != null) Salida.Linea("X " + x.Ruta); }
        else { danados++; Salida.Aviso(x.Ruta + ": dañado o incompleto" + (Destino != null ? " (guardado como .incompleto)" : "")); }
    }
}

static class Programa
{
    static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        try
        {
            if (args.Length == 0) return Ayuda();
            switch (args[0].ToLowerInvariant())
            {
                case "crear": return Crear(args);
                case "extraer": return Extraer(args, false);
                case "verificar": return Extraer(args, true);
                case "listar": return Listar(args);
                default: return Ayuda();
            }
        }
        catch (Exception ex)
        {
            Salida.Linea("ERROR " + ex.Message);
            return 1;
        }
    }

    static int Ayuda()
    {
        Console.Error.WriteLine("ccb crear <base> [--nivel rapido|normal|maximo] [--parte MB] [--hilos N] [--desde \"aaaa-MM-dd HH:mm:ss\"] [--excluir patrón]... -C <carpeta> <elemento>...");
        Console.Error.WriteLine("ccb extraer <archivo.001.ccb|archivo.ccbx> <destino> [--no-sobrescribir] [--solo patrón]");
        Console.Error.WriteLine("ccb verificar <archivo.001.ccb|archivo.ccbx>");
        Console.Error.WriteLine("ccb listar <archivo.001.ccb|archivo.ccbx>");
        return 1;
    }

    static Regex Comodin(string patron, bool rutaCompleta)
    {
        string re = "^" + Regex.Escape(patron).Replace(@"\*", ".*").Replace(@"\?", ".") + "$";
        if (rutaCompleta && patron.IndexOf('/') < 0) re = "(^|/)" + re.Substring(1);
        return new Regex(re, RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
    }

    static int Crear(string[] args)
    {
        if (args.Length < 2) return Ayuda();
        Creador c = new Creador();
        c.Base = Path.GetFullPath(args[1]);
        for (int i = 2; i < args.Length; i++)
        {
            switch (args[i])
            {
                case "--nivel":
                    string n = args[++i].ToLowerInvariant();
                    c.Nivel = n == "rapido" ? CompressionLevel.Fastest : CompressionLevel.Optimal;
                    break;
                case "--parte": c.MaxParte = Math.Max(8, long.Parse(args[++i], CultureInfo.InvariantCulture)) * 1024 * 1024; break;
                case "--hilos": c.Hilos = Math.Max(1, int.Parse(args[++i], CultureInfo.InvariantCulture)); break;
                case "--desde": c.Desde = DateTime.ParseExact(args[++i], "yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture); break;
                case "--excluir": c.Exclusiones.Add(Comodin(args[++i], false)); break;
                case "-C": c.Origenes.Add(new string[] { args[i + 1], args[i + 2] }); i += 2; break;
                default: throw new ArgumentException("Opción desconocida: " + args[i]);
            }
        }
        if (c.Origenes.Count == 0) throw new ArgumentException("No hay nada que copiar (falta -C carpeta elemento).");
        Directory.CreateDirectory(Path.GetDirectoryName(c.Base));
        return c.Ejecutar();
    }

    static int Extraer(string[] args, bool soloVerificar)
    {
        if (args.Length < (soloVerificar ? 2 : 3)) return Ayuda();
        Restaurador r = new Restaurador();
        using (r.L = new Lector(args[1]))
        {
            int i = 2;
            if (!soloVerificar) { r.Destino = Path.GetFullPath(args[2]); Directory.CreateDirectory(r.Destino); i = 3; }
            for (; i < args.Length; i++)
            {
                if (args[i] == "--no-sobrescribir") r.NoSobrescribir = true;
                else if (args[i] == "--solo") r.Solo = Comodin(args[++i], true);
                else throw new ArgumentException("Opción desconocida: " + args[i]);
            }
            return r.Ejecutar();
        }
    }

    static int Listar(string[] args)
    {
        if (args.Length < 2) return Ayuda();
        using (Lector l = new Lector(args[1]))
        {
            List<EntradaIndice> ind = l.LeerIndice();
            if (ind == null)
            {
                ind = new List<EntradaIndice>();
                foreach (Registro r in l.Todos(delegate (string m) { Salida.Aviso(m); }))
                {
                    if (!r.CrcOk || (r.Clase != F.ARCHIVO && r.Clase != F.CARPETA)) continue;
                    EntradaIndice e = new EntradaIndice();
                    e.Clase = (byte)r.Clase; e.Tipo = r.Tipo; e.Parte = r.Parte; e.Pos = r.Pos;
                    if (r.Clase == F.ARCHIVO && r.Datos.Length >= 26)
                    {
                        e.Tamano = (long)F.L64(r.Datos, 4); e.Mtime = (long)F.L64(r.Datos, 12);
                        e.Ruta = Encoding.UTF8.GetString(r.Datos, 26, Math.Min(F.L16(r.Datos, 24), r.Datos.Length - 26));
                    }
                    else if (r.Datos.Length >= 14)
                    {
                        e.Mtime = (long)F.L64(r.Datos, 0);
                        e.Ruta = Encoding.UTF8.GetString(r.Datos, 14, Math.Min(F.L16(r.Datos, 12), r.Datos.Length - 14));
                    }
                    else continue;
                    ind.Add(e);
                }
            }
            long total = 0; int n = 0;
            foreach (EntradaIndice e in ind)
            {
                string fecha = F.DeMs(e.Mtime).ToLocalTime().ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture);
                if (e.Clase == F.CARPETA) Salida.Linea(string.Format("{0,14} {1}  {2,-22} {3}/", "<carpeta>", fecha, "", e.Ruta));
                else
                {
                    Salida.Linea(string.Format(CultureInfo.InvariantCulture, "{0,14:N0} {1}  {2,-22} {3}", e.Tamano, fecha, Tipos.Nombre(e.Tipo), e.Ruta));
                    total += e.Tamano; n++;
                }
            }
            Salida.Linea(string.Format(CultureInfo.InvariantCulture, "RESUMEN archivos={0} original={1} partes={2}", n, total, l.Total));
            return Salida.Avisos > 0 ? 2 : 0;
        }
    }
}
