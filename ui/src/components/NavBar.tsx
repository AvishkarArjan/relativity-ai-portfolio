import { useEffect, useState } from "react";
import { Button, Flex, Menu, Portal, Text } from "@chakra-ui/react"
import { Link } from "react-router-dom";
import { runHealthCheck } from "../utils"
import { MdCheckCircle, MdError } from "react-icons/md";
import { FaUser } from "react-icons/fa";


export default function NavBar() {

    const [systemStatus, setSystemStatus] = useState({
        api: 0,
        db: 0
    })

    useEffect(() => {
        const fetchData = async () => {
            const res = await runHealthCheck();
            // console.log(res);
            setSystemStatus({
                api: res.api,
                db: res.db
            })
        };

        fetchData();
    }, []);

    return (
        <Flex padding={4} margin={0} justify={"space-between"} align={"center"}>


            <Menu.Root >
                <Menu.Trigger asChild>
                    <Button colorPalette={"blue"} variant="surface" size="sm">
                        Menu
                    </Button>
                </Menu.Trigger>
                <Portal>
                    <Menu.Positioner>
                        <Menu.Content>
                            <Menu.Item value="//"><Link to={"/"}>Dashboard</Link></Menu.Item>
                            <Menu.Item value="/profiles"><Link to={"/profiles"}>Profiles</Link></Menu.Item>
                            <Menu.Item value="/analysis-list"><Link to={"/analysis-list"}>Analysis</Link></Menu.Item>
                            <Menu.Item value="/data-sources"><Link to={"/data-sources"}>Manage Data sources</Link></Menu.Item>
                        </Menu.Content>
                    </Menu.Positioner>
                </Portal>
            </Menu.Root>

            <Text fontWeight={"medium"} textStyle={"3xl"}>Relativity AI Portfolio</Text>

            <Flex justify={"space-between"} gap={10}>

                <Flex gap={2} align={"center"}>

                    <Text textStyle={"sm"} fontWeight={"bold"}>System </Text>
                    <Text textStyle={"sm"} >API:</Text>
                    {
                        systemStatus.api ?
                            <MdCheckCircle color="green" />
                            :
                            <MdError color="red" />
                    }
                    <Text textStyle={"sm"} >DB: </Text>
                    {
                        systemStatus.db ?
                            <MdCheckCircle color="green" />
                            :
                            <MdError color="red" />
                    }
                </Flex>

                <FaUser />

            </Flex>


        </Flex>


    )
}