// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
using System;
using System.IO;
using System.Net;

internal static class Server
{
    private const string Address = "http://localhost:8000/";

    private static string ContentType(string path)
    {
        switch (Path.GetExtension(path).ToLowerInvariant())
        {
            case ".html": return "text/html; charset=utf-8";
            case ".js": return "text/javascript; charset=utf-8";
            case ".css": return "text/css; charset=utf-8";
            case ".json": return "application/json; charset=utf-8";
            case ".svg": return "image/svg+xml";
            case ".png": return "image/png";
            default: return "application/octet-stream";
        }
    }

    private static void Handle(HttpListenerContext context, string root)
    {
        HttpListenerRequest request = context.Request;
        HttpListenerResponse response = context.Response;
        try
        {
            if (request.HttpMethod != "GET" && request.HttpMethod != "HEAD")
            {
                response.StatusCode = 405;
                return;
            }
            if (request.Url.AbsolutePath == "/")
            {
                response.Redirect("/codeplug/index.html");
                return;
            }
            string relative = Uri.UnescapeDataString(request.Url.AbsolutePath).TrimStart('/').Replace('/', Path.DirectorySeparatorChar);
            string path = Path.GetFullPath(Path.Combine(root, relative));
            if (!path.StartsWith(root, StringComparison.OrdinalIgnoreCase) || !File.Exists(path))
            {
                response.StatusCode = 404;
                return;
            }
            using (FileStream input = File.OpenRead(path))
            {
                response.ContentType = ContentType(path);
                response.ContentLength64 = input.Length;
                response.Headers["Cache-Control"] = "no-cache";
                response.Headers["X-Content-Type-Options"] = "nosniff";
                if (request.HttpMethod == "GET") input.CopyTo(response.OutputStream);
            }
        }
        catch (ArgumentException) { response.StatusCode = 400; }
        catch (UnauthorizedAccessException e) { response.StatusCode = 403; Console.Error.WriteLine("Request failed: " + e.Message); }
        catch (IOException e) { Console.Error.WriteLine("Request failed: " + e.Message); }
        catch (HttpListenerException e) { Console.Error.WriteLine("Request failed: " + e.Message); }
        finally { response.Close(); }
    }

    private static int Main(string[] args)
    {
        if (args.Length > 1 || (args.Length == 1 && args[0] != "--no-browser"))
        {
            Console.Error.WriteLine("Usage: RadioFoundry-Programmer.exe [--no-browser]");
            return 2;
        }
        string root = Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "site")) + Path.DirectorySeparatorChar;
        if (!File.Exists(Path.Combine(root, "codeplug", "index.html")))
        {
            Console.Error.WriteLine("The programmer files are missing. Reinstall the offline programmer.");
            return 1;
        }
        try
        {
            using (HttpListener listener = new HttpListener())
            {
                listener.Prefixes.Add(Address);
                listener.Prefixes.Add("http://127.0.0.1:8000/");
                listener.Start();
                Console.WriteLine("Open Google Chrome or Microsoft Edge and go to " + Address);
                Console.WriteLine("Keep this window open while programming. Press Ctrl+C to stop.");
                while (true) Handle(listener.GetContext(), root);
            }
        }
        catch (HttpListenerException e)
        {
            Console.Error.WriteLine("Could not start the server on port 8000: " + e.Message);
            return 1;
        }
    }
}
