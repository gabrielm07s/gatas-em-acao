#include "boss_state_machine.hpp"
#include "combat_resolver.hpp"
#include "progress_manager.hpp"
#include "spec_database.hpp"

// Included so the Stage D contracts are compiled on every platform.
#include "stage_d/lan_sync_manager.hpp"
#include "partner_ai.hpp"
#include "pet_controller.hpp"

#include <gdextension_interface.h>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/godot.hpp>

using namespace godot;

static void initialize_gatas_core(ModuleInitializationLevel p_level) {
	if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(gatas_core::SpecDatabase);
		GDREGISTER_CLASS(gatas_core::CombatResolver);
		GDREGISTER_CLASS(gatas_core::BossStateMachine);
		GDREGISTER_CLASS(gatas_core::ProgressManager);
		GDREGISTER_CLASS(gatas_core::d1::PetController);
		GDREGISTER_CLASS(gatas_core::d1::PartnerAI);
	}
}

static void uninitialize_gatas_core(ModuleInitializationLevel p_level) {}

extern "C" GDExtensionBool GDE_EXPORT gatas_core_library_init(GDExtensionInterfaceGetProcAddress p_get_proc_address,
		GDExtensionClassLibraryPtr p_library, GDExtensionInitialization *r_initialization) {
	GDExtensionBinding::InitObject init(p_get_proc_address, p_library, r_initialization);
	init.register_initializer(initialize_gatas_core);
	init.register_terminator(uninitialize_gatas_core);
	init.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
	return init.init();
}
