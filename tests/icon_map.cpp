#include "icon_map.h"
#include <fstream>
#include <iterator>
#include <iostream>
#include <stdexcept>

int main(int argc, char** argv) {
    try {
        if (argc != 2) throw std::runtime_error("Pass the original icon map");
        std::ifstream input(argv[1]);
        if (!input) throw std::runtime_error("Cannot read map");
        const std::string text{std::istreambuf_iterator<char>(input), {}};
        const material_icon::IconMap map(text);
        const auto check = [&](std::string name, std::string path, std::string language,
                               bool folder, bool expanded, bool root, bool light, std::string expected) {
            const auto index = map.Resolve(name,path,language,folder,expanded,root,light);
            if (map.AssetPaths().at(index) != "icons/"+expected+".png")
                throw std::runtime_error("Unexpected match for "+path+"/"+name);
        };
        if (map.AssetPaths().size() != 1192) throw std::runtime_error("Original asset count changed");
        check("index.ts","src/index.ts","",false,false,false,false,"typescript");
        check("INDEX.TS","SRC\\INDEX.TS","",false,false,false,false,"typescript");
        check("package.json","package.json","",false,false,false,false,"nodejs");
        check("Dockerfile","Dockerfile","",false,false,false,false,"docker");
        check("unknown.zzz","unknown.zzz","typescript",false,false,false,false,"typescript");
        check("unknown.zzz","unknown.zzz","",false,false,false,false,"file");
        check("src","src","",true,false,false,false,"folder-src");
        check("src","src","",true,true,false,false,"folder-src-open");
        check("node_modules","node_modules","",true,false,false,false,"folder-node");
        bool rejected = false;
        try { material_icon::IconMap invalid("xide-icon-theme 1\nasset \"bad\" \"../bad.png\"\n"); }
        catch (const std::invalid_argument&) { rejected = true; }
        if (!rejected) throw std::runtime_error("Unsafe asset path accepted");
        std::cout << "Original map matching and asset path rejection passed\n";
    } catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
