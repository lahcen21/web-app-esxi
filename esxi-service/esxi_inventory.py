import argparse
import os
import ssl
import sys
from getpass import getpass

from pyVim.connect import SmartConnect, Disconnect
from pyVmomi import vim, vmodl


def get_obj(content, vimtype, name=None):
    """Récupère les objets managés de l'infrastructure"""
    return [item for item in content.viewManager.CreateContainerView(
        content.rootFolder, [vimtype], True).view if name is None or item.name == name]

def collect_esxi_info(host_ip, user, password, disable_ssl_verification=False):
    si = None
    inventory = {}
    try:
        context = ssl._create_unverified_context() if disable_ssl_verification else None

        si = SmartConnect(host=host_ip, user=user, pwd=password, sslContext=context)
        content = si.RetrieveContent()

        print(f"\n{'='*60}")
        print(f" CONNEXION RÉUSSIE À : {host_ip}")
        print(f"{'='*60}\n")

        # 1. INFORMATIONS DE L'HÔTE ESXi
        host = get_obj(content, vim.HostSystem)[0]
        summary = host.summary
        inventory['host'] = {
            'model': summary.hardware.model,
            'version': summary.config.product.fullName,
            'cpu_cores': summary.hardware.numCpuCores,
            'memory_gb': f"{summary.hardware.memorySize / 1024**3:.2f}",
            'status': summary.runtime.connectionState
        }

        # 2. DATASTORES
        inventory['datastores'] = []
        for ds in host.datastore:
            inventory['datastores'].append({
                'name': ds.name,
                'type': ds.summary.type,
                'free_gb': f"{ds.summary.freeSpace / 1024**3:.2f}",
                'capacity_gb': f"{ds.summary.capacity / 1024**3:.2f}"
            })

        # 3. RÉSEAUX ET VLANS
        inventory['networks'] = []
        if hasattr(host.configManager.networkSystem, 'networkInfo'):
            port_groups = host.configManager.networkSystem.networkInfo.portgroup
            for pg in port_groups:
                inventory['networks'].append({
                    'port_group': pg.spec.name,
                    'vlan_id': pg.spec.vlanId,
                    'vswitch': pg.spec.vswitchName
                })

        # 4. MACHINES VIRTUELLES (STATUS & CONFIG)
        vms = get_obj(content, vim.VirtualMachine)
        inventory['vms'] = []
        for vm in vms:
            inventory['vms'].append({
                'moid': vm._moId, # Managed Object ID, unique identifier
                'name': vm.summary.config.name,
                'status': vm.summary.runtime.powerState,
                'cpus': vm.summary.config.numCpu,
                'memory_mb': vm.summary.config.memorySizeMB,
                'ip': vm.summary.guest.ipAddress if vm.summary.guest.ipAddress else "N/A"
            })
        
        return inventory

    except vim.fault.InvalidLogin as e:
        print(f"Erreur: Nom d'utilisateur ou mot de passe incorrect pour {host_ip}.", file=sys.stderr)
        return None
    except ConnectionRefusedError:
        print(f"Erreur: Connexion refusée. Vérifiez l'adresse IP ({host_ip}) et l'état du service.", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Une erreur inattendue est survenue : {e}", file=sys.stderr)
        return None
    finally:
        if si:
            # Déconnexion propre
            Disconnect(si)

def wait_for_task(task):
    """Attend la fin d'une tâche vSphere."""
    while task.info.state not in [vim.TaskInfo.State.success, vim.TaskInfo.State.error]:
        pass  # Simple busy-wait, ok for quick tasks
    if task.info.state == vim.TaskInfo.State.error:
        raise task.info.error

def manage_vm_power(host_ip, user, password, vm_moid, operation, disable_ssl_verification=False):
    """Gère l'état d'alimentation d'une VM (powerOn, powerOff, suspend, reset)."""
    si = None
    try:
        context = ssl._create_unverified_context() if disable_ssl_verification else None
        si = SmartConnect(host=host_ip, user=user, pwd=password, sslContext=context)
        
        # Retrouver la VM par son MoID
        vm = vim.VirtualMachine(vm_moid)
        vm._stub = si._stub # Lier l'objet VM à la session de connexion

        task = None
        if operation == 'powerOn' and vm.runtime.powerState != 'poweredOn':
            task = vm.PowerOnVM_Task()
        elif operation == 'powerOff' and vm.runtime.powerState != 'poweredOff':
            task = vm.PowerOffVM_Task()
        elif operation == 'suspend' and vm.runtime.powerState == 'poweredOn':
            task = vm.SuspendVM_Task()
        elif operation == 'reset' and vm.runtime.powerState == 'poweredOn':
            task = vm.ResetVM_Task()
        else:
            return {"success": True, "message": f"Aucune action requise pour l'état actuel de la VM {vm.name}."}

        wait_for_task(task)
        return {"success": True, "message": f"Opération '{operation}' réussie pour la VM {vm.name}."}

    except vmodl.MethodFault as e:
        return {"success": False, "message": e.msg}
    except Exception as e:
        return {"success": False, "message": str(e)}
    finally:
        if si:
            Disconnect(si)

def delete_vm(host_ip, user, password, vm_moid, disable_ssl_verification=False):
    """Supprime une VM de l'inventaire."""
    si = None
    try:
        context = ssl._create_unverified_context() if disable_ssl_verification else None
        si = SmartConnect(host=host_ip, user=user, pwd=password, sslContext=context)
        
        vm = vim.VirtualMachine(vm_moid)
        vm._stub = si._stub

        if vm.runtime.powerState != 'poweredOff':
            return {"success": False, "message": f"La VM {vm.name} doit être éteinte avant de pouvoir être supprimée."}

        task = vm.Destroy_Task()
        wait_for_task(task)
        return {"success": True, "message": f"La VM {vm.name} a été supprimée avec succès."}

    except vmodl.MethodFault as e:
        return {"success": False, "message": e.msg}
    except Exception as e:
        return {"success": False, "message": str(e)}
    finally:
        if si:
            Disconnect(si)

def print_inventory(inventory):
    """Affiche l'inventaire formaté dans la console."""
    if not inventory:
        print("Aucune donnée d'inventaire à afficher.", file=sys.stderr)
        return

    # Hôte
    host = inventory['host']
    print(f"--- HÔTE ESXi ---")
    print(f"Modèle: {host['model']}")
    print(f"Version: {host['version']}")
    print(f"CPU: {host['cpu_cores']} cœurs")
    print(f"RAM: {host['memory_gb']} GB")
    print(f"Statut: {host['status']}\n")

    # Datastores
    print(f"--- DATASTORES ---")
    for ds in inventory['datastores']:
        print(f"[{ds['name']}] Type: {ds['type']} | Libre: {ds['free_gb']}GB / {ds['capacity_gb']}GB")
    print("")

    # Réseaux
    print(f"--- RÉSEAUX & VLANS ---")
    for net in inventory['networks']:
        print(f"PortGroup: {net['port_group']} | VLAN: {net['vlan_id']} | Switch: {net['vswitch']}")
    print("")

    # VMs
    print(f"--- MACHINES VIRTUELLES ---")
    header = f"{'Nom VM':<25} {'Statut':<10} {'CPU':<5} {'RAM (MB)':<10} {'IP Adr':<15}"
    print(header)
    print("-" * len(header))
    for vm in inventory['vms']:
        print(f"{vm['name']:<25} {vm['status']:<10} {vm['cpus']:<5} {vm['memory_mb']:<10} {vm['ip']:<15}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Génère un rapport d'inventaire pour un hôte ESXi.")
    parser.add_argument('-s', '--host', required=True, help="Adresse IP ou nom d'hôte de l'ESXi.")
    parser.add_argument('-u', '--user', default=os.environ.get('ESXI_USER', 'root'), help="Nom d'utilisateur. Par défaut: 'root' ou variable d'env ESXI_USER.")
    parser.add_argument('-p', '--password', help="Mot de passe. Si non fourni, il sera demandé de manière sécurisée.")
    parser.add_argument('-k', '--insecure', action='store_true', help="Ignorer la vérification du certificat SSL (non recommandé).")

    args = parser.parse_args()

    # Demander le mot de passe de manière sécurisée s'il n'est pas fourni
    if not args.password:
        try:
            password = getpass(f"Entrez le mot de passe pour {args.user}@{args.host}: ")
        except (KeyboardInterrupt, EOFError):
            print("\nOpération annulée.")
            sys.exit(1)
    else:
        password = args.password

    inventory_data = collect_esxi_info(args.host, args.user, password, args.insecure)
    
    if inventory_data:
        print_inventory(inventory_data)