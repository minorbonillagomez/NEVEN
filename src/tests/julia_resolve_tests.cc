#include <gtest/gtest.h>
#include <map>
#include "julia_resolve.h"

namespace {
// Modelo minimo de Julia: Main contiene modulos y valores; un puntero nulo es "no existe".
struct Node { bool module; std::map<std::string, Node*> members; };
struct FakeOps {
  Node nothing_node{false, {}};
  Node main_node{true, {}};
  Node* nothing() { return &nothing_node; }
  Node* main_module() { return &main_node; }
  Node* get_function(const std::string &n) { auto it = main_node.members.find(n); return it == main_node.members.end() ? nullptr : it->second; }
  Node* get_global(Node *m, const std::string &n) {
    if (m == nullptr) throw std::runtime_error("null module dereference");  // en Julia: el proceso muere
    auto it = m->members.find(n); return it == m->members.end() ? nullptr : it->second;
  }
  bool is_module(Node *v) { return v->module; }
};
std::vector<std::string> Parts(std::initializer_list<const char*> l) { return {l.begin(), l.end()}; }
}

// Regresion: install-application-pointer llamaba RJ2XCL.InstallApplicationPointer y el
// modulo RJ2XCL no existe (startup.jl define NEVEN), lo que mataba ControlJulia.exe.
TEST(JuliaResolveTests, MissingModuleReturnsNothingWithoutDereferencingNull) {
  FakeOps ops;
  Node neven{true, {}};
  ops.main_node.members["NEVEN"] = &neven;
  Node* r = nullptr;
  EXPECT_NO_THROW(r = ResolveDottedName<Node*>(Parts({"RJ2XCL", "InstallApplicationPointer"}), ops));
  EXPECT_EQ(r, ops.nothing());
}

TEST(JuliaResolveTests, MissingFunctionInExistingModuleReturnsNothing) {
  FakeOps ops;
  Node neven{true, {}};
  ops.main_node.members["NEVEN"] = &neven;
  EXPECT_EQ(ResolveDottedName<Node*>(Parts({"NEVEN", "Nope"}), ops), ops.nothing());
}

TEST(JuliaResolveTests, IntermediateNonModuleReturnsNothing) {
  FakeOps ops;
  Node value{false, {}};
  ops.main_node.members["X"] = &value;
  EXPECT_EQ(ResolveDottedName<Node*>(Parts({"X", "Y", "Z"}), ops), ops.nothing());
}

TEST(JuliaResolveTests, ResolvesExistingFunctionAndSimpleName) {
  FakeOps ops;
  Node fn{false, {}};
  Node neven{true, {{"SetCallbacks", &fn}}};
  ops.main_node.members["NEVEN"] = &neven;
  ops.main_node.members["f"] = &fn;
  EXPECT_EQ(ResolveDottedName<Node*>(Parts({"NEVEN", "SetCallbacks"}), ops), &fn);
  EXPECT_EQ(ResolveDottedName<Node*>(Parts({"f"}), ops), &fn);
}