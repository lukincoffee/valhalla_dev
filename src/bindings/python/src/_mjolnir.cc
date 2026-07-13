#include "baldr/rapidjson_utils.h"
#include "midgard/logging.h"
#include "mjolnir/util.h"

#include <boost/property_tree/ptree.hpp>
#include <nanobind/nanobind.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/vector.h>

#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace nb = nanobind;
namespace vm = valhalla::midgard;
namespace mj = valhalla::mjolnir;

namespace {

boost::property_tree::ptree configure(const std::string& config) {
  boost::property_tree::ptree pt;
  try {
    std::ifstream file(config);
    if (file.good()) {
      rapidjson::read_json(file, pt);
    } else {
      std::istringstream stream(config);
      rapidjson::read_json(stream, pt);
    }
    vm::logging::ConfigureFromPtree(pt);
  } catch (...) { throw std::runtime_error("Failed to load config from: " + config); }
  return pt;
}

} // namespace

NB_MODULE(_mjolnir, m) {
  m.doc() = "Valhalla tile building utilities";

  nb::enum_<mj::BuildStage>(m, "BuildStage",
                            "Stages of the Valhalla tile building pipeline, in order.")
      .value("INITIALIZE", mj::BuildStage::kInitialize)
      .value("PARSE_WAYS", mj::BuildStage::kParseWays)
      .value("PARSE_RELATIONS", mj::BuildStage::kParseRelations)
      .value("PARSE_NODES", mj::BuildStage::kParseNodes)
      .value("CONSTRUCT_EDGES", mj::BuildStage::kConstructEdges)
      .value("BUILD", mj::BuildStage::kBuild)
      .value("ENHANCE", mj::BuildStage::kEnhance)
      .value("FILTER", mj::BuildStage::kFilter)
      .value("TRANSIT", mj::BuildStage::kTransit)
      .value("BSS", mj::BuildStage::kBss)
      .value("HIERARCHY", mj::BuildStage::kHierarchy)
      .value("SHORTCUTS", mj::BuildStage::kShortcuts)
      .value("RESTRICTIONS", mj::BuildStage::kRestrictions)
      .value("ELEVATION", mj::BuildStage::kElevation)
      .value("VALIDATE", mj::BuildStage::kValidate)
      .value("CLEANUP", mj::BuildStage::kCleanup);

  m.def("build_tile_set",
        [](const std::string& config, const std::vector<std::string>& input_files,
           mj::BuildStage start_stage, mj::BuildStage end_stage) -> bool {
          return mj::build_tile_set(configure(config), input_files, start_stage, end_stage);
        },
        nb::arg("config"), nb::arg("input_files"),
        nb::arg("start_stage") = mj::BuildStage::kInitialize,
        nb::arg("end_stage") = mj::BuildStage::kCleanup,
        nb::call_guard<nb::gil_scoped_release>(),
        "Build Valhalla routing tiles from OSM PBF input files.\n\n"
        ":param config: Path to a Valhalla JSON config file or an inline JSON string.\n"
        ":param input_files: List of OSM PBF file paths.\n"
        ":param start_stage: Starting BuildStage (default: INITIALIZE).\n"
        ":param end_stage: Ending BuildStage (default: CLEANUP).\n"
        ":returns: True if tile building succeeded.\n"
        ":raises RuntimeError: If config is invalid or tile building fails.");
}
